-- SOLO LECTURA; requiere ambas migraciones aplicadas. Ejecutar el archivo completo.
-- Esta consulta administrativa NO prueba las políticas con sesiones Auth reales.
SELECT jsonb_pretty(jsonb_build_object(
    'database_name', current_database(),
    'execution_role', current_user,
    'validation_marker', obj_description('aquasmart'::regnamespace, 'pg_namespace')::jsonb,
    'counts', (
        SELECT jsonb_object_agg(entity, actual_rows) FROM (
            SELECT 'residentials' AS entity, count(*) AS actual_rows FROM aquasmart.residentials
            UNION ALL SELECT 'sectors', count(*) FROM aquasmart.sectors
            UNION ALL SELECT 'tanks', count(*) FROM aquasmart.tanks
            UNION ALL SELECT 'sensors', count(*) FROM aquasmart.sensors
            UNION ALL SELECT 'sensor_readings', count(*) FROM aquasmart.sensor_readings
            UNION ALL SELECT 'incidents', count(*) FROM aquasmart.incidents
            UNION ALL SELECT 'incident_events', count(*) FROM aquasmart.incident_events
            UNION ALL SELECT 'alerts', count(*) FROM aquasmart.alerts
        ) counts
    ),
    'expected_after_seed', '{"residentials":1,"sectors":3,"tanks":3,"sensors":9,"sensor_readings":48,"incidents":3,"incident_events":6,"alerts":3}'::jsonb,
    'tables_and_rls', (
        SELECT jsonb_agg(jsonb_build_object(
            'table', c.relname, 'owner', pg_get_userbyid(c.relowner),
            'rls_enabled', c.relrowsecurity, 'rls_forced', c.relforcerowsecurity
        ) ORDER BY c.relname)
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'aquasmart' AND c.relkind IN ('r','p','f')
    ),
    'columns', (
        SELECT jsonb_agg(jsonb_build_object(
            'table', c.relname, 'column', a.attname,
            'type', format_type(a.atttypid, a.atttypmod), 'not_null', a.attnotnull,
            'default', pg_get_expr(d.adbin, d.adrelid)
        ) ORDER BY c.relname, a.attnum)
        FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
        WHERE n.nspname = 'aquasmart' AND c.relkind = 'r' AND a.attnum > 0 AND NOT a.attisdropped
    ),
    'constraints', (
        SELECT jsonb_agg(jsonb_build_object(
            'table', c.relname, 'name', k.conname, 'type', k.contype,
            'validated', k.convalidated, 'definition', pg_get_constraintdef(k.oid)
        ) ORDER BY c.relname, k.conname)
        FROM pg_constraint k JOIN pg_class c ON c.oid = k.conrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'aquasmart'
    ),
    'indexes', (
        SELECT jsonb_agg(jsonb_build_object('name', indexname, 'definition', indexdef) ORDER BY indexname)
        FROM pg_indexes WHERE schemaname = 'aquasmart'
    ),
    'triggers', (
        SELECT jsonb_agg(jsonb_build_object(
            'table', c.relname, 'name', t.tgname, 'enabled', t.tgenabled,
            'definition', pg_get_triggerdef(t.oid)
        ) ORDER BY c.relname, t.tgname)
        FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'aquasmart' AND NOT t.tgisinternal
    ),
    'functions', (
        SELECT jsonb_agg(jsonb_build_object(
            'name', p.proname, 'security_definer', p.prosecdef, 'settings', p.proconfig
        ) ORDER BY p.proname)
        FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'aquasmart'
    ),
    'schema_api_privileges', (
        SELECT jsonb_agg(jsonb_build_object(
            'role', r.rolname, 'usage', has_schema_privilege(r.oid, 'aquasmart', 'USAGE'),
            'create', has_schema_privilege(r.oid, 'aquasmart', 'CREATE')
        ) ORDER BY r.rolname)
        FROM pg_roles r WHERE r.rolname IN ('anon','authenticated')
    ),
    'table_api_privileges', (
        SELECT jsonb_agg(jsonb_build_object(
            'role', r.rolname, 'table', c.relname,
            'any_table_privilege', has_table_privilege(r.oid, c.oid, 'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'),
            'any_column_privilege', has_any_column_privilege(r.oid, c.oid, 'SELECT,INSERT,UPDATE,REFERENCES')
        ) ORDER BY r.rolname, c.relname)
        FROM pg_roles r CROSS JOIN pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE r.rolname IN ('anon','authenticated') AND n.nspname = 'aquasmart' AND c.relkind = 'r'
    ),
    'function_api_privileges', (
        SELECT jsonb_agg(jsonb_build_object(
            'role', r.rolname, 'function', p.proname,
            'execute', has_function_privilege(r.oid, p.oid, 'EXECUTE')
        ) ORDER BY r.rolname, p.proname)
        FROM pg_roles r CROSS JOIN pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE r.rolname IN ('anon','authenticated') AND n.nspname = 'aquasmart'
    ),
    'rls_policies', (
        SELECT coalesce(jsonb_agg(jsonb_build_object(
            'table', tablename, 'policy', policyname, 'roles', roles, 'command', cmd
        ) ORDER BY tablename, policyname), '[]'::jsonb)
        FROM pg_policies WHERE schemaname = 'aquasmart'
    ),
    'api_exposed_schemas_in_this_session', current_setting('pgrst.db_schemas', true),
    'api_exposure_note', 'Si NULL no está verificado; comprobar Exposed schemas en el panel. No incluir aquasmart.'
)) AS verification;
