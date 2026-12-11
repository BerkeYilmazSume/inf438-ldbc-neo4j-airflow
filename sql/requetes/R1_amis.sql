-- R1. Qui sont les amis de X ?   Paramètres : %(personX)s
SELECT p.id, p.first_name AS prenom, p.last_name AS nom
FROM amis a
JOIN person p ON p.id = a.ami
WHERE a.id = %(personX)s
ORDER BY p.id
