-- Ouro: uma linha por pessoa, com as tres fontes lado a lado e a causa provavel.

CREATE OR REPLACE TABLE ouro_dias AS
  SELECT coalesce(p.matricula, a.matricula) AS matricula,
         coalesce(p.data, a.data)           AS data,
         coalesce(p.horas, 0)               AS ponto,
         coalesce(a.horas, 0)               AS aprovado
  FROM (SELECT matricula, data, sum(horas) AS horas FROM prata_ponto GROUP BY ALL) p
  FULL JOIN (SELECT matricula, data, sum(horas) AS horas FROM prata_aprovacoes GROUP BY ALL) a
    ON a.matricula = p.matricula AND a.data = p.data;

-- Dias uteis do mes de referencia, para enxergar faltas (dia util sem ponto).
CREATE OR REPLACE TABLE ouro_dias_uteis AS
  SELECT CAST(d AS DATE) AS data
  FROM range(
         (SELECT date_trunc('month', min(data)) FROM prata_ponto),
         (SELECT date_trunc('month', min(data)) + INTERVAL 1 MONTH FROM prata_ponto),
         INTERVAL 1 DAY) t(d)
  WHERE isodow(d) <= 5 AND CAST(d AS DATE) NOT IN (SELECT data FROM prata_feriados);

CREATE OR REPLACE TABLE ouro_conferencia AS
WITH horas AS (
  SELECT matricula,
         sum(ponto)                                                   AS ponto,
         sum(aprovado)                                                AS aprovado,
         sum(aprovado) FILTER (WHERE ponto = 0)                       AS aprovado_sem_ponto,
         sum(greatest(ponto - aprovado, 0))                           AS cortado_pelo_gestor,
         sum(ponto) FILTER (WHERE isodow(data) = 6)                   AS sabado,
         sum(ponto) FILTER (WHERE data IN (SELECT data FROM prata_feriados)) AS feriado
  FROM ouro_dias GROUP BY matricula
),
pago AS (
  SELECT matricula,
         sum(horas)                                  AS pago,
         sum(horas) FILTER (WHERE rubrica = 'PLANTAO') AS pago_plantao,
         sum(horas) FILTER (WHERE rubrica = 'FERIADO') AS pago_feriado
  FROM prata_folha GROUP BY matricula
),
repetido AS (
  SELECT matricula, sum((n - 1) * horas) AS horas_repetidas
  FROM (SELECT matricula, rubrica, horas, count(*) AS n FROM prata_folha GROUP BY ALL HAVING count(*) > 1)
  GROUP BY matricula
),
faltas AS (
  SELECT p.matricula, count(*) AS dias_de_falta
  FROM prata_pessoas p CROSS JOIN ouro_dias_uteis u
  WHERE NOT EXISTS (SELECT 1 FROM prata_ponto x WHERE x.matricula = p.matricula AND x.data = u.data)
  GROUP BY p.matricula
),
base AS (
  SELECT p.matricula, p.nome, p.valor_hora, h.ponto, h.aprovado, g.pago,
         coalesce(r.horas_repetidas, 0)    AS repetido,
         coalesce(h.aprovado_sem_ponto, 0) AS sem_ponto,
         h.cortado_pelo_gestor             AS cortado,
         coalesce(h.sabado, 0)             AS sabado,
         coalesce(h.feriado, 0)            AS feriado,
         coalesce(g.pago_plantao, 0)       AS pago_plantao,
         coalesce(g.pago_feriado, 0)       AS pago_feriado,
         coalesce(f.dias_de_falta, 0)      AS faltas
  FROM prata_pessoas p
  JOIN horas h    USING (matricula)
  JOIN pago g     USING (matricula)
  LEFT JOIN repetido r USING (matricula)
  LEFT JOIN faltas f   USING (matricula)
)
-- A ordem das regras importa: da explicacao mais especifica para a mais generica.
SELECT matricula, nome, ponto, aprovado, pago,
       CASE
         WHEN repetido > 0                                   THEN 'HORA_EXTRA_EM_DOBRO'
         WHEN sem_ponto > 0                                  THEN 'APROVACAO_SEM_PONTO'
         WHEN cortado > {tolerancia}                         THEN 'GESTOR_APROVOU_MENOS'
         WHEN sabado > 0 AND pago_plantao = 0                THEN 'PLANTAO_NAO_PAGO'
         WHEN feriado > 0 AND pago_feriado = 0               THEN 'FERIADO_NAO_PAGO'
         WHEN faltas > 0 AND pago - aprovado = 8 * faltas    THEN 'FALTA_NAO_DESCONTADA'
         WHEN abs(pago - aprovado) > {tolerancia}            THEN 'AJUSTE_MANUAL'
       END AS causa,
       round((pago - ponto) * valor_hora, 2) AS impacto
FROM base;
