-- Amis communs de X et Z.   Paramètres : %(personX)s, %(personZ)s
SELECT p.id, p.first_name AS prenom, p.last_name AS nom
FROM amis ax
JOIN amis az ON az.ami = ax.ami
JOIN person p ON p.id = ax.ami
WHERE ax.id = %(personX)s AND az.id = %(personZ)s
ORDER BY p.id
