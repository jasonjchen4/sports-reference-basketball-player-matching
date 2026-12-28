-- Generate possible links, preserving the original ID as a key.
WITH careers AS (
 SELECT person_id, MIN(year_id) AS start, MAX(year_id) AS finish,
        first_name(person_id) AS first, last_name(person_id) AS last
 FROM players GROUP BY person_id
)
SELECT a.person_id, b.person_id
FROM careers a JOIN careers b ON a.person_id < b.person_id
WHERE (a.first = b.first AND a.last = b.last)
   OR (a.last = b.last AND (substr(a.first,1,1) = substr(b.first,1,1)
                           OR edits(a.first,b.first) <= 1))
   OR (a.first = b.first AND
       (edits(a.last,b.last) <= 1 OR EXISTS (
          SELECT 1 FROM players p JOIN players q ON p.school_id = q.school_id
          WHERE p.person_id = a.person_id AND q.person_id = b.person_id
       )))
ORDER BY 1,2;
