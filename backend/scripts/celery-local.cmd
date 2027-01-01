@echo off
rem Arranca Celery en local (Windows): un worker y el planificador (beat) en dos ventanas.
rem En Windows beat no puede ir dentro del worker: por eso son dos procesos.
rem Debe quedarse en marcha: ejecuta cada dia la importacion de PLACSP.
cd /d "%~dp0.."
set CELERY=.venv\Scripts\celery.exe
if not exist "%CELERY%" set CELERY=celery
start "LicitaRadar Celery worker" %CELERY% -A config worker -E -l INFO -n worker.celery@%%h --pool=solo
start "LicitaRadar Celery beat" %CELERY% -A config beat -l INFO -n beat.celery@%%h --schedule var\celery\celerybeat-schedule
