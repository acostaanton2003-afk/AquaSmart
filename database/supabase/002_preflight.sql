-- SOLO LECTURA. Ejecutar únicamente tras autorización específica.
-- Cotejar externamente la URL del panel con edetpdjblacfooheyvsa antes de ejecutar.
-- El nombre del proyecto y current_database() no prueban su identidad.
SELECT jsonb_pretty(jsonb_build_object(
    'database_name', current_database(),
    'execution_role', current_user,
    'postgres_version', current_setting('server_version'),
    'can_create_schema', has_database_privilege(current_user, current_database(), 'CREATE'),
    'can_use_temp', has_database_privilege(current_user, current_database(), 'TEMPORARY'),
    'aquasmart_exists', to_regnamespace('aquasmart') IS NOT NULL,
    'aquasmart_owner', (
        SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = 'aquasmart'
    ),
    'aquasmart_marker', (
        SELECT obj_description(oid, 'pg_namespace') FROM pg_namespace WHERE nspname = 'aquasmart'
    ),
    'public_tables', (
        SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind IN ('r','p','f')
    ),
    'auth_users', (SELECT count(*) FROM auth.users),
    'storage_objects', (SELECT count(*) FROM storage.objects),
    'api_settings', 'Confirmar en el panel: permisos automáticos OFF; RLS automático ON; aquasmart NO expuesto'
)) AS preflight;
