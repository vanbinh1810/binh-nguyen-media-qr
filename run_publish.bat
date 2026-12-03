@echo off
chcp 65001 >nul
title Binh Nguyen Media - Xuat Album & Ma QR

cd /d "%~dp0"

if "%~1"=="" (
    echo ============================================================
    echo   BINH NGUYEN MEDIA - TRA ANH TUC THI QUA MA QR
    echo ============================================================
    echo.
    echo Cach dung nhanh:
    echo   1. Keo tha 1 file anh hoac 1 thu muc anh vao file run_publish.bat nay.
    echo   2. Hoac nhap duong dan thu muc anh ngay ben duoi:
    echo.
    set /p TARGET="Nhap duong dan anh hoac thu muc (hoac an Enter de chay che do --watch thu muc inbox): "
    if "%TARGET%"=="" (
        python publish_session.py --watch inbox
    ) else (
        set /p TITLE="Nhap ten su kien / khach hang (bo trong de dung mac dinh): "
        if "%TITLE%"=="" (
            python publish_session.py "%TARGET%"
        ) else (
            python publish_session.py "%TARGET%" --title "%TITLE%"
        )
    )
) else (
    echo Dang xu ly: %~1
    set /p TITLE="Nhap ten su kien / khach hang (bo trong de dung mac dinh): "
    if "%TITLE%"=="" (
        python publish_session.py "%~1"
    ) else (
        python publish_session.py "%~1" --title "%TITLE%"
    )
)

echo.
pause
