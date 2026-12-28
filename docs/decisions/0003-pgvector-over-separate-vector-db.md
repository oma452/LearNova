# ADR 0003: pgvector inside Postgres instead of a separate vector DB

Lesson chunks, enrollments and vectors live in one Postgres database.
Access control is a JOIN/WHERE on lesson ids in the same query as vector
search, so a student cannot retrieve another classroom's chunks through a
separate store that forgot the filter. One database also means one backup,
one migration history, and full-text search (tsvector) next to the vectors
for hybrid retrieval. Trade-off: Postgres is not a specialised vector
engine at very large scale; HNSW indexes and the school-sized corpus make
that acceptable here.
