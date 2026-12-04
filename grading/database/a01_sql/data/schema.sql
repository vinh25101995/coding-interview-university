CREATE TABLE dept(id int PRIMARY KEY, name text);
CREATE TABLE emp(id int PRIMARY KEY, name text, dept_id int REFERENCES dept, manager_id int REFERENCES emp, salary int, hired date);
CREATE TABLE login(user_id int, day date);
