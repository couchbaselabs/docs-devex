CREATE OR REPLACE PROCEDURE copy_top_earners(p_count IN NUMBER) IS
  CURSOR c1 IS
    SELECT empno, ename, sal FROM emp
    ORDER BY sal DESC;
  v_empno emp.empno%TYPE;
  v_ename emp.ename%TYPE;
  v_sal   emp.sal%TYPE;
BEGIN
  OPEN c1;
  FOR i IN 1..p_count LOOP
    FETCH c1 INTO v_empno, v_ename, v_sal;
    EXIT WHEN c1%NOTFOUND;
    INSERT INTO top_earners VALUES (v_empno, v_ename, v_sal);
  END LOOP;
  CLOSE c1;
  COMMIT;
END;
