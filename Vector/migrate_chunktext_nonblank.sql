-- Run after checking existing chunks against the new whitespace rule.
BEGIN;
ALTER TABLE vectors
  DROP CONSTRAINT vectors_chunktext_nonblank,
  ADD CONSTRAINT vectors_chunktext_nonblank
    CHECK (length(btrim(chunktext, U&'\0009\000a\000b\000c\000d\001c\001d\001e\001f\0020\0085\00a0\1680\2000\2001\2002\2003\2004\2005\2006\2007\2008\2009\200a\2028\2029\202f\205f\3000')) > 0);
COMMIT;
