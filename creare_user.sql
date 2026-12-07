-- se ruleaza ca postgres

-- utilizatorul aplicatiei
CREATE USER matei WITH PASSWORD '1234';

-- baza de date
CREATE DATABASE bd;
GRANT ALL PRIVILEGES ON DATABASE bd TO matei;

-- schema pentru tabelele django
\c bd
CREATE SCHEMA IF NOT EXISTS django;
GRANT USAGE, CREATE ON SCHEMA django TO matei;
ALTER ROLE matei IN DATABASE bd SET search_path TO django;
