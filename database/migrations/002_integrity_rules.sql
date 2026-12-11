-- 002: reglas que no caben en CHECK/FK, sin motor de análisis ni privilegios elevados.
BEGIN;

CREATE FUNCTION aquasmart.guard_identity() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, aquasmart AS $$
BEGIN
    IF NEW.id IS DISTINCT FROM OLD.id OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
        RAISE EXCEPTION 'id y created_at son inmutables' USING ERRCODE = '23514';
    END IF;
    IF TG_TABLE_NAME = 'sectors' THEN
        IF NEW.residential_id IS DISTINCT FROM OLD.residential_id THEN
            RAISE EXCEPTION 'No reasignar sectores' USING ERRCODE = '23514';
        END IF;
    ELSIF TG_TABLE_NAME = 'tanks' THEN
        IF NEW.sector_id IS DISTINCT FROM OLD.sector_id THEN
            RAISE EXCEPTION 'No reasignar tanques' USING ERRCODE = '23514';
        END IF;
    ELSIF TG_TABLE_NAME = 'sensors' THEN
        IF ROW(NEW.tank_id, NEW.measurement_kind, NEW.flow_role)
            IS DISTINCT FROM ROW(OLD.tank_id, OLD.measurement_kind, OLD.flow_role) THEN
            RAISE EXCEPTION 'La identidad de medición del sensor es inmutable' USING ERRCODE = '23514';
        END IF;
    ELSIF TG_TABLE_NAME = 'incidents' THEN
        IF ROW(NEW.sector_id, NEW.tank_id, NEW.source)
            IS DISTINCT FROM ROW(OLD.sector_id, OLD.tank_id, OLD.source) THEN
            RAISE EXCEPTION 'No reasignar una incidencia histórica' USING ERRCODE = '23514';
        END IF;
        -- Permite SET NULL de la FK futura de Auth, no reasignar autor.
        IF NEW.reporter_id IS DISTINCT FROM OLD.reporter_id AND NEW.reporter_id IS NOT NULL THEN
            RAISE EXCEPTION 'No reasignar autor' USING ERRCODE = '23514';
        END IF;
        IF NEW.updated_at < OLD.updated_at THEN
            RAISE EXCEPTION 'updated_at no puede retroceder' USING ERRCODE = '23514';
        END IF;
    ELSIF TG_TABLE_NAME = 'alerts' THEN
        IF ROW(NEW.sensor_id, NEW.reading_id, NEW.rule_code, NEW.opened_at, NEW.source, NEW.severity)
            IS DISTINCT FROM ROW(OLD.sensor_id, OLD.reading_id, OLD.rule_code, OLD.opened_at, OLD.source, OLD.severity) THEN
            RAISE EXCEPTION 'No reasignar una alerta' USING ERRCODE = '23514';
        END IF;
        IF OLD.closed_at IS NOT NULL AND NEW.closed_at IS DISTINCT FROM OLD.closed_at THEN
            RAISE EXCEPTION 'Una alerta cerrada no se reabre ni se refecha' USING ERRCODE = '23514';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER protect_residential_identity BEFORE UPDATE ON aquasmart.residentials
FOR EACH ROW EXECUTE FUNCTION aquasmart.guard_identity();
CREATE TRIGGER protect_sector_identity BEFORE UPDATE ON aquasmart.sectors
FOR EACH ROW EXECUTE FUNCTION aquasmart.guard_identity();
CREATE TRIGGER protect_tank_identity BEFORE UPDATE ON aquasmart.tanks
FOR EACH ROW EXECUTE FUNCTION aquasmart.guard_identity();
CREATE TRIGGER protect_sensor_identity BEFORE UPDATE ON aquasmart.sensors
FOR EACH ROW EXECUTE FUNCTION aquasmart.guard_identity();
CREATE TRIGGER protect_incident_identity BEFORE UPDATE ON aquasmart.incidents
FOR EACH ROW EXECUTE FUNCTION aquasmart.guard_identity();
CREATE TRIGGER protect_alert_identity BEFORE UPDATE ON aquasmart.alerts
FOR EACH ROW EXECUTE FUNCTION aquasmart.guard_identity();

CREATE FUNCTION aquasmart.validate_reading() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, aquasmart AS $$
DECLARE
    sensor_kind text;
BEGIN
    IF TG_OP <> 'INSERT' THEN
        RAISE EXCEPTION 'Las lecturas históricas no se modifican ni eliminan' USING ERRCODE = '23514';
    END IF;
    SELECT measurement_kind INTO sensor_kind FROM aquasmart.sensors WHERE id = NEW.sensor_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Sensor inexistente' USING ERRCODE = '23503';
    END IF;
    IF sensor_kind = 'level' AND NOT (NEW.value BETWEEN 0 AND 100) THEN
        RAISE EXCEPTION 'Nivel fuera de 0 a 100' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER validate_sensor_reading BEFORE INSERT OR UPDATE OR DELETE ON aquasmart.sensor_readings
FOR EACH ROW EXECUTE FUNCTION aquasmart.validate_reading();

CREATE FUNCTION aquasmart.validate_alert_sensor() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, aquasmart AS $$
DECLARE
    sensor_row aquasmart.sensors%ROWTYPE;
BEGIN
    SELECT * INTO sensor_row FROM aquasmart.sensors WHERE id = NEW.sensor_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Sensor inexistente' USING ERRCODE = '23503';
    END IF;
    IF (NEW.rule_code = 'low_level' AND sensor_row.measurement_kind <> 'level') OR
       (NEW.rule_code = 'possible_leak' AND
        (sensor_row.measurement_kind <> 'flow' OR sensor_row.flow_role IS DISTINCT FROM 'outlet')) THEN
        RAISE EXCEPTION 'Regla incompatible con el sensor' USING ERRCODE = '23514';
    END IF;
    -- No calcula anomalías: solo valida el tipo de referencia y regla.
    RETURN NEW;
END;
$$;
CREATE TRIGGER validate_alert_sensor BEFORE INSERT OR UPDATE ON aquasmart.alerts
FOR EACH ROW EXECUTE FUNCTION aquasmart.validate_alert_sensor();

CREATE FUNCTION aquasmart.validate_new_incident() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, aquasmart AS $$
BEGIN
    IF NEW.status <> 'open' THEN
        RAISE EXCEPTION 'Una incidencia nueva inicia abierta' USING ERRCODE = '23514';
    END IF;
    IF (NEW.source = 'user_report' AND NEW.reporter_id IS NULL) OR
       (NEW.source = 'demo_seed' AND NEW.reporter_id IS NOT NULL) THEN
        RAISE EXCEPTION 'Autor incompatible con origen del reporte' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER validate_new_incident BEFORE INSERT ON aquasmart.incidents
FOR EACH ROW EXECUTE FUNCTION aquasmart.validate_new_incident();

CREATE FUNCTION aquasmart.guard_incident_event() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, aquasmart AS $$
DECLARE
    incident_row aquasmart.incidents%ROWTYPE;
    last_event aquasmart.incident_events%ROWTYPE;
BEGIN
    IF TG_OP = 'UPDATE' THEN
        -- Única modificación de historia: anonimizar el actor al retirar una cuenta.
        -- No se otorga UPDATE a roles de aplicación; la autorización se integra después.
        IF OLD.actor_id IS NOT NULL AND NEW.actor_id IS NULL AND
           (to_jsonb(NEW) - 'actor_id') = (to_jsonb(OLD) - 'actor_id') THEN
            RETURN NEW;
        END IF;
        RAISE EXCEPTION 'No modificar eventos históricos' USING ERRCODE = '23514';
    ELSIF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'No eliminar eventos históricos' USING ERRCODE = '23514';
    END IF;

    -- Serializa eventos del mismo incidente antes de consultar la secuencia.
    SELECT * INTO incident_row FROM aquasmart.incidents WHERE id = NEW.incident_id FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Incidencia inexistente' USING ERRCODE = '23503';
    END IF;
    IF (incident_row.source = 'user_report' AND NEW.actor_id IS NULL) OR
       (incident_row.source = 'demo_seed' AND NEW.actor_id IS NOT NULL) THEN
        RAISE EXCEPTION 'Actor incompatible con origen del reporte' USING ERRCODE = '23514';
    END IF;
    SELECT * INTO last_event FROM aquasmart.incident_events
    WHERE incident_id = NEW.incident_id ORDER BY sequence_number DESC LIMIT 1;
    IF NOT FOUND THEN
        IF NEW.sequence_number <> 1 OR NEW.from_status IS NOT NULL OR NEW.to_status <> 'open'
           OR NEW.created_at <> incident_row.created_at THEN
            RAISE EXCEPTION 'Evento inicial inválido' USING ERRCODE = '23514';
        END IF;
    ELSE
        IF NEW.sequence_number <> last_event.sequence_number + 1
           OR NEW.from_status IS DISTINCT FROM last_event.to_status
           OR incident_row.status <> last_event.to_status
           OR NEW.created_at < last_event.created_at THEN
            RAISE EXCEPTION 'Secuencia, estado previo o fecha incoherente' USING ERRCODE = '23514';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER guard_incident_event BEFORE INSERT OR UPDATE OR DELETE ON aquasmart.incident_events
FOR EACH ROW EXECUTE FUNCTION aquasmart.guard_incident_event();

CREATE FUNCTION aquasmart.sync_incident_status() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, aquasmart AS $$
BEGIN
    UPDATE aquasmart.incidents
    SET status = NEW.to_status, updated_at = greatest(updated_at, NEW.created_at)
    WHERE id = NEW.incident_id;
    RETURN NEW;
END;
$$;
CREATE TRIGGER sync_incident_status AFTER INSERT ON aquasmart.incident_events
FOR EACH ROW EXECUTE FUNCTION aquasmart.sync_incident_status();

CREATE FUNCTION aquasmart.create_initial_incident_event() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, aquasmart AS $$
BEGIN
    -- El UUID puede coincidir entre tablas: evento inicial determinista, sin otro catálogo.
    INSERT INTO aquasmart.incident_events
        (id, incident_id, actor_id, sequence_number, from_status, to_status, created_at)
    VALUES (NEW.id, NEW.id, NEW.reporter_id, 1, NULL, 'open', NEW.created_at);
    RETURN NEW;
END;
$$;
CREATE TRIGGER a_create_initial_incident_event AFTER INSERT ON aquasmart.incidents
FOR EACH ROW EXECUTE FUNCTION aquasmart.create_initial_incident_event();

CREATE FUNCTION aquasmart.check_incident_history() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, aquasmart AS $$
DECLARE
    current_status text;
    latest_status text;
BEGIN
    -- Consulta el estado final, no una versión intermedia de NEW de un evento diferido.
    SELECT status INTO current_status FROM aquasmart.incidents WHERE id = NEW.id;
    IF NOT FOUND THEN
        RETURN NULL;
    END IF;
    SELECT to_status INTO latest_status FROM aquasmart.incident_events
    WHERE incident_id = NEW.id ORDER BY sequence_number DESC LIMIT 1;
    IF latest_status IS NULL OR latest_status <> current_status THEN
        RAISE EXCEPTION 'El estado requiere un evento histórico coherente' USING ERRCODE = '23514';
    END IF;
    RETURN NULL;
END;
$$;
CREATE CONSTRAINT TRIGGER z_incident_history_consistency
AFTER INSERT OR UPDATE ON aquasmart.incidents DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW EXECUTE FUNCTION aquasmart.check_incident_history();

-- Sin SECURITY DEFINER ni EXECUTE público. Los permisos de aplicación quedan pendientes.
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA aquasmart FROM PUBLIC;
COMMIT;
