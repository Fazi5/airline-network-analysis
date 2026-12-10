@echo off
REM Runs the Neo4j side of the Spark vs Neo4j comparison with Miniconda Python.
REM Everything the script prints is also saved to run_neo4j_log.txt in this folder.
cd /d "%~dp0"
set PY=%USERPROFILE%\miniconda3\python.exe
if not exist "%PY%" set PY=%USERPROFILE%\anaconda3\python.exe
if not exist "%PY%" (echo Could not find Miniconda or Anaconda Python. & pause & exit /b 1)
echo Using %PY%
"%PY%" -m pip install --quiet neo4j pandas
set PYTHONUNBUFFERED=1
"%PY%" run_neo4j.py 2> run_neo4j_errors.txt
echo.
echo Finished. You can close this window.
pause
