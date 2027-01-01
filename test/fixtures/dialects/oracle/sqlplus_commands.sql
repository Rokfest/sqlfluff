PROMPT this is an Oracle SQL newline delimited prompt statement
SET SCAN OFF
ACCEPT var
ACC short_var
ACCEPT myvar PROMPT 'Enter value; then press Enter'
REMARK
REMARK this is a SQL*Plus remark
REM
REM this is a SQL*Plus remark abbreviation
SELECT job_id FROM employees;

DECLARE
acc NUMBER;
BEGIN
NULL;
END;
/

DECLARE
rem NUMBER;
BEGIN
NULL;
END;
/

DECLARE
    acc := 1; -- comment
BEGIN
    NULL;
END;
/

DECLARE
    rem := 1; -- comment
BEGIN
    NULL;
END;
/

-- Command words and names which start with them, inside statements.
SELECT x FROM PROMPT_LOG;

SELECT acc FROM t
WHERE x = 1;

SELECT a, rem FROM t
WHERE x = 1;

SELECT prompt, accept, remark FROM t;

-- The same words at the start of a continuation line.
SELECT
    acc,
    rem,
    prompt
FROM
    accept
WHERE
    rem = 1;

BEGIN
    acc := 1;
    rem := 2;
END;
/

-- Commands at the start of a statement, in either case.
prompt hello there
PROMPT it's done
Prompt (1/2); it's done
accept my_var prompt 'Enter a value'
acc other_var
remark it's a comment
rem another (comment);
SELECT 1 FROM dual;
rem after a semicolon
