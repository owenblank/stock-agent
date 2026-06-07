@echo off
REM 测试运行脚本（Windows）
echo ========================================
echo Running Tests for Stock Quant Agent
echo ========================================
echo.

echo Checking dependencies...
python -c "import pytest" 2>nul
if errorlevel 1 (
    echo Installing pytest and dependencies...
    pip install pytest pytest-cov pytest-mock
)

echo.
echo Running unit tests...
python -m pytest tests/unit/ -v -m unit --tb=short

if errorlevel 1 (
    echo.
    echo Some tests failed. Please check the output above.
) else (
    echo.
    echo All unit tests passed successfully!
)

echo.
pause
