-- Bronze: copia fiel das fontes, tudo como texto. Nada e corrigido aqui.
CREATE OR REPLACE TABLE bronze_ponto AS
  SELECT * FROM read_csv('{raw}/ponto.csv', header = true, all_varchar = true);
CREATE OR REPLACE TABLE bronze_aprovacoes AS
  SELECT * FROM read_csv('{raw}/aprovacoes.csv', header = true, all_varchar = true);
CREATE OR REPLACE TABLE bronze_folha AS
  SELECT * FROM read_csv('{raw}/folha.csv', header = true, delim = ';', all_varchar = true);
CREATE OR REPLACE TABLE bronze_feriados AS
  SELECT * FROM read_csv('{raw}/feriados.csv', header = true, all_varchar = true);
