1. Step login server
#  psql -U postgres

2. create a new user with pass
#  CREATE USER laravue WITH PASSWORD 'laravue123';
#  ALTER USER laravue WITH SUPERUSER;

3. exit
# \q

4. Quick Verification
# \conninfo

5. normal login after password enter (-d "default database")
# psql -U laravue -d postgres

5. Force login
# psql -U laravue -d laravue123 -W

6. Create the Database with Owner

    # CREATE DATABASE db_test OWNER laravue;

7. Grant all privileges
    # GRANT ALL PRIVILEGES ON DATABASE db_test TO laravue;

8. Verify Ownership
    # \l


9. Run the migration command inside your backend container:
```bash
docker compose exec backend alembic upgrade head

# You can verify what tables are actually in your DB by running:
docker compose exec db psql -U laravue -d db_smartalgo_0001 -c "\dt"
