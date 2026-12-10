[app]

# ---------------------------------
# Основные параметры приложения
# ---------------------------------

# Название (отображаемое в лаунчере)
title = Клевер_4

# Уникальное имя пакета (без пробелов)
package.name = clever_4

# Уникальный домен (обычно в обратном порядке)
package.domain = com.clever_4

# Основная точка входа вашего приложения
source.main = main.py

# Директория с исходниками (обычно корневая папка проекта)
source.dir = .

# Расширения файлов, которые нужно включать в сборку
# (чтобы рядом с .py попадали .png, .jpg, .ttf и т.д.)
source.include_exts = py,png,jpg,ttf,json,txt

# Паттерны (шаблоны) для включения файлов в APK
source.exclude_dirs = data,files,tests
source.exclude_patterns = assets/icon.png,assets/splash.png

# Картинка-иконка приложения и presplash
icon.filename = %(source.dir)s/assets/icon-v2.png
icon.adaptive_foreground.filename = %(source.dir)s/assets/icon-foreground-v2.png
icon.adaptive_background.filename = %(source.dir)s/assets/icon-background-v2.png
presplash.filename = %(source.dir)s/assets/splash-v2.png
android.presplash_color = #0D1523

# Короткое текстовое описание
description = Тренировки и отслеживание когнитивных навыков

# Версия приложения (формат X.Y.Z)
version = 2.0.0

# Автор(ы)
author = Vladislav Lerdon Team

# ---------------------------------
# Python / Kivy / зависимости
# ---------------------------------

# Основные зависимости, которые будут установлены внутри APK.
# Указываем без пробелов, разделяя запятой:
requirements = python3,kivy==2.2.1

# Ядро Python-for-Android:
p4a.branch = v2024.01.21

# ---------------------------------
# Параметры Android
# ---------------------------------

# Версии SDK/NDK/API (Android)
android.api = 33
android.minapi = 21
android.ndk = 25b
android.ndk_api = 21

# Сборка через конкретный SDK и Build Tools (опционально, Buildozer сам его подтянет)
android.sdk = 33
android.numeric_version = 102110001

# Архитектуры, которые должна поддерживать сборка.
# Если не указать какую-либо, библиотеки туда не попадут.
android.archs = arm64-v8a, armeabi-v7a

# Если нужно собирать «bundle» (AAB) вместо «apk», переключите в True
android.bundle = False

# Полностью прозрачное приложение (полноэкранное)
fullscreen = 1

# Уровень логов (0–verbosity: debug, 1: info, 2: warning, 3: error)
log_level = 0

# ---------------------------------
# Release-подпись
# ---------------------------------

# Включаем режим «release»
android.release = True

# Если вы хотите явно задать, что артефакт — только .apk (не AAB), указываем:
android.release_artifact = apk

# ---------------------------------
# Прочие параметры сборки
# ---------------------------------

# Если собрать «не очищая» предыдущие артефакты, ускоряется отладка
buildozer.build_logfile = buildozer.log

# Ориентация экрана (portrait или landscape)
orientation = portrait
