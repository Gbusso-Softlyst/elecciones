-- Tabla de candidatos extraídos de PDFs judiciales
-- Elecciones Municipales Corrientes 2025

CREATE TABLE candidatos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_completo VARCHAR(255) NOT NULL,
    dni VARCHAR(20) NOT NULL,
    categoria VARCHAR(50) NOT NULL,  -- INTENDENTE, VICEINTENDENTE, CONCEJAL TITULAR, CONCEJAL SUPLENTE
    partido VARCHAR(255) NOT NULL,
    municipio VARCHAR(255) NOT NULL,
    orden_lista INTEGER DEFAULT 0,   -- Para concejales, su orden en la lista
    fecha_extraccion DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(dni, categoria, municipio, partido),
    INDEX idx_candidatos_municipio (municipio),
    INDEX idx_candidatos_partido (partido),
    INDEX idx_candidatos_categoria (categoria),
    INDEX idx_candidatos_dni (dni)
);

-- Vista resumen por municipio
CREATE VIEW vista_resumen_municipios AS
SELECT 
    municipio,
    COUNT(*) as total_candidatos,
    COUNT(DISTINCT partido) as total_partidos,
    COUNT(CASE WHEN categoria = 'INTENDENTE' THEN 1 END) as intendentes,
    COUNT(CASE WHEN categoria = 'VICEINTENDENTE' THEN 1 END) as viceintendentes,
    COUNT(CASE WHEN categoria = 'CONCEJAL TITULAR' THEN 1 END) as concejales_titulares,
    COUNT(CASE WHEN categoria = 'CONCEJAL SUPLENTE' THEN 1 END) as concejales_suplentes
FROM candidatos
GROUP BY municipio
ORDER BY total_candidatos DESC;

-- Vista resumen por partido
CREATE VIEW vista_resumen_partidos AS
SELECT 
    partido,
    COUNT(*) as total_candidatos,
    COUNT(DISTINCT municipio) as municipios_participa,
    COUNT(CASE WHEN categoria = 'INTENDENTE' THEN 1 END) as candidatos_intendente,
    COUNT(CASE WHEN categoria = 'VICEINTENDENTE' THEN 1 END) as candidatos_viceintendente,
    COUNT(CASE WHEN categoria LIKE 'CONCEJAL%' THEN 1 END) as candidatos_concejales
FROM candidatos
GROUP BY partido
ORDER BY total_candidatos DESC;

-- Comandos de inserción de ejemplo
-- INSERT INTO candidatos (nombre_completo, dni, categoria, partido, municipio, orden_lista)
-- VALUES ('ANTONIO CÉSAR HERRERA', '22322916', 'INTENDENTE', 'NUEVA ALIANZA BONPLAND', 'BONPLAND', 0);
