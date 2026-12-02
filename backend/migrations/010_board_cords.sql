CREATE TABLE writing_boards (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 code text NOT NULL UNIQUE,
 sleeve_mm integer NOT NULL CHECK(sleeve_mm BETWEEN 2 AND 12)
);
CREATE TABLE cord_sleeves (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 code text NOT NULL UNIQUE,
 diameter_mm integer NOT NULL CHECK(diameter_mm BETWEEN 2 AND 12),
 material text NOT NULL CHECK(material IN ('cotton','woven')),
 state text NOT NULL DEFAULT 'rack' CHECK(state IN ('rack','assigned'))
);
