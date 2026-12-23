-- Prata: tipos certos, matricula padronizada, duplicidade tecnica removida, lixo em quarentena.

-- A folha define quem existe no cadastro. Linhas repetidas NAO sao removidas: podem ser pagamento em dobro.
CREATE OR REPLACE TABLE prata_folha AS
  SELECT CAST(matricula AS INTEGER) AS matricula, nome, rubrica,
         CAST(replace(horas, ',', '.') AS DOUBLE)      AS horas,
         CAST(replace(valor_hora, ',', '.') AS DOUBLE) AS valor_hora
  FROM bronze_folha;

CREATE OR REPLACE TABLE prata_pessoas AS
  SELECT matricula, any_value(nome) AS nome, max(valor_hora) AS valor_hora
  FROM prata_folha GROUP BY matricula;

CREATE OR REPLACE TABLE quarentena_ponto AS
  SELECT *, 'matricula sem cadastro' AS motivo
  FROM bronze_ponto
  WHERE CAST(matricula AS INTEGER) NOT IN (SELECT matricula FROM prata_pessoas);

-- O relogio reenvia batidas: linhas identicas contam uma vez.
CREATE OR REPLACE TABLE prata_ponto AS
  SELECT matricula, data,
         (date_diff('minute', data + entrada, data + saida) - intervalo_min) / 60.0 AS horas
  FROM (
    SELECT DISTINCT CAST(matricula AS INTEGER) AS matricula, CAST(data AS DATE) AS data,
           CAST(entrada AS TIME) AS entrada, CAST(saida AS TIME) AS saida,
           CAST(intervalo_min AS INTEGER) AS intervalo_min
    FROM bronze_ponto
  )
  WHERE matricula IN (SELECT matricula FROM prata_pessoas);

CREATE OR REPLACE TABLE prata_aprovacoes AS
  SELECT CAST(replace(matricula, 'MAT-', '') AS INTEGER) AS matricula,
         CAST(strptime(data, '%d/%m/%Y') AS DATE)         AS data,
         CAST(horas_aprovadas AS DOUBLE)                  AS horas
  FROM bronze_aprovacoes;

CREATE OR REPLACE TABLE prata_feriados AS
  SELECT CAST(data AS DATE) AS data, nome FROM bronze_feriados;
