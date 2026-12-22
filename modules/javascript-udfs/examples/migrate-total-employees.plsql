CREATE OR REPLACE FUNCTION total_employees(p_deptno IN NUMBER)
RETURN NUMBER IS
  v_total NUMBER := 0;
BEGIN
  SELECT COUNT(*) INTO v_total FROM emp WHERE deptno = p_deptno;
  RETURN v_total;
END;
/

SELECT dname, total_employees(deptno) AS staff FROM dept ORDER BY deptno;
