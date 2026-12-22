CREATE OR REPLACE PROCEDURE add_department(
  p_deptno IN  NUMBER,
  p_dname  IN  VARCHAR2,
  p_status OUT VARCHAR2) IS
BEGIN
  INSERT INTO dept (deptno, dname) VALUES (p_deptno, p_dname);
  COMMIT;
  p_status := 'added';
EXCEPTION
  WHEN DUP_VAL_ON_INDEX THEN
    p_status := 'exists';
  WHEN OTHERS THEN
    RAISE;
END;
