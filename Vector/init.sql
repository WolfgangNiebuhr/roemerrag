-- Datei: init.sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS vectors (
  id SERIAL PRIMARY KEY,
  chunk_id TEXT NOT NULL,
  embedding_set_id TEXT NOT NULL,
  vector VECTOR(1024),
  chunktext TEXT NOT NULL,
  -- Match the Unicode whitespace removed by Python str.strip().
  CONSTRAINT vectors_chunktext_nonblank CHECK (length(btrim(chunktext, U&'\0009\000a\000b\000c\000d\001c\001d\001e\001f\0020\0085\00a0\1680\2000\2001\2002\2003\2004\2005\2006\2007\2008\2009\200a\2028\2029\202f\205f\3000')) > 0),
  CONSTRAINT vectors_chunk_id_embedding_key UNIQUE (chunk_id, embedding_set_id)
);

-- HNSW-Indizes für euklidische Distanz und Cosinus-Distanz
CREATE INDEX IF NOT EXISTS vectors_vector_idx ON vectors USING hnsw (vector vector_l2_ops);
CREATE INDEX IF NOT EXISTS vectors_cosine_idx ON vectors USING hnsw (vector vector_cosine_ops);
