@echo off
REM Runs the Neo4j side of the Spark vs Neo4j comparison (Windows).
REM Needs a running Neo4j database with the Graph Data Science plugin (see README).
REM Everything the script prints is also saved to run_neo4j_log.txt in this folder.
cd /d "%~dp0"
set PY=%USERPROFILE%\miniconda3\python.exe
if not exist "%PY%" set PY=%USERPROFILE%\anaconda3\python.exe
if not exist "%PY%" set PY=python
echo Using %PY%
"%PY%" -m pip install --quiet neo4j pandas
if errorlevel 1 (echo Could not run Python. Install Python 3.10+ and try again. & pause & exit /b 1)
set PYTHONUNBUFFERED=1
"%PY%" run_neo4j.py 2> run_neo4j_errors.txt
echo.
echo Finished. Results are in benchmark_neo4j.csv and neo4j_results.csv. Errors, if any, are in run_neo4j_errors.txt.
pause
