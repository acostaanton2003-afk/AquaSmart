-- Adaptador FUTURO, manual y separado. No ejecutar sin autorizar integración Supabase.
-- Requiere esquema general + reglas y auth.users existente. No crea cuentas ni políticas.
BEGIN;
ALTER TABLE aquasmart.incidents
    ADD CONSTRAINT incidents_reporter_auth_fk FOREIGN KEY (reporter_id)
    REFERENCES auth.users(id) ON DELETE SET NULL ON UPDATE RESTRICT;
ALTER TABLE aquasmart.incident_events
    ADD CONSTRAINT incident_events_actor_auth_fk FOREIGN KEY (actor_id)
    REFERENCES auth.users(id) ON DELETE SET NULL ON UPDATE RESTRICT;
-- No habilitar acceso de API automáticamente: siguen sin políticas permisivas.
REVOKE ALL ON SCHEMA aquasmart FROM anon, authenticated;
REVOKE ALL ON ALL TABLES IN SCHEMA aquasmart FROM anon, authenticated;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA aquasmart FROM anon, authenticated;
COMMIT;
