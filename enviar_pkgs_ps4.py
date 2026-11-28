import concurrent.futures
import http.server
import io
import json
import math
import os
import queue
import re
import shutil
import socket
import socketserver
import struct
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox
import urllib.error
import urllib.parse
import urllib.request
import wave

try:
    import winsound
except ImportError:
    winsound = None

try:
    import psutil
except ImportError:
    psutil = None

import customtkinter as ctk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

DEFAULT_PS4_IP = "192.168.2.9"
RPI_PORTS = (12801, 12800)
DEFAULT_HTTP_PORT = 8000
FALLBACK_HTTP_PORT = 8088
WAIT_BETWEEN_PKGS_SEC = 10
CHUNK_SIZE = 4 * 1024 * 1024
READAHEAD_CHUNKS = 8
SOCKET_SNDBUF_SIZE = 8 * 1024 * 1024
LIBRARY_FILENAME = "biblioteca_ps4.json"

STATE_LOCK = threading.Lock()

LANGUAGES = [
    ("pt", "Português (Brasil / Portugal)"),
    ("en", "English (USA / UK)"),
    ("es", "Español"),
    ("fr", "Français"),
    ("de", "Deutsch"),
    ("it", "Italiano"),
    ("ru", "Русский (Russian)"),
    ("ar", "العربية (Arabic)"),
    ("hi", "हिन्दी (Hindi / Indian)"),
    ("zh", "中文 (Chinese)"),
    ("ja", "日本語 (Japanese)"),
    ("ko", "한국어 (Korean)"),
]

TRANSLATIONS = {
    "pt": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "Procurando PS4 na rede...",
        "scanning_sub": "Varrendo sub-rede local ({ips}) nas portas 12801 e 12800...",
        "no_ps4_found": "Nenhum PS4 encontrado na rede local",
        "no_ps4_sub": "Verifique se o aplicativo 'Remote PKG Installer' está aberto na tela do PS4\nou escolha uma das opções abaixo:",
        "btn_retry_scan": "↻ Procurar Novamente",
        "btn_manual_ip": "⌨ Digitar IP do PS4",
        "btn_offline_lib": "📁 Modo Offline",
        "console_ps4": "Console PS4:",
        "no_ps4_select": "⚠ Nenhum PS4 encontrado (Modo Offline)",
        "rescan_select": "↻ Buscar PS4 na rede novamente...",
        "manual_ip_select": "⌨ Digitar IP do PS4 manualmente...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 Pasta",
        "refresh_games": "↻ Atualizar",
        "settings_btn": "⚙ Configs",
        "rescan_ps4_btn": "📡 Buscar PS4",
        "send_games": "▶ Enviar Jogos (F9)",
        "stop_send": "■ Parar Envio (F9)",
        "queue_title": "Fila de Envio ({count})",
        "clear_queue": "🧹 Limpar Fila",
        "empty_queue": "A fila de envio está vazia.\nDê duplo clique em qualquer jogo abaixo para adicioná-lo à fila.",
        "col_name": "Nome do jogo ▲▼",
        "col_size": "Tamanho ▲▼",
        "col_prog": "Progresso",
        "col_speed": "Velocidade",
        "col_status": "Status ▲▼",
        "col_actions": "Ações",
        "lib_title": "Jogos Disponíveis ({count})",
        "lib_tip": "Duplo clique: fila  •  F2: renomear  •  Del: retirar  •  F1: atalhos",
        "queue_all_btn": "+ Enfileirar Todos",
        "search_lbl": "🔍",
        "search_placeholder": "Buscar jogo por nome ou Title ID (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "Nome do jogo",
        "col_lib_tid": "Title ID / Tipo",
        "col_lib_size": "Tamanho",
        "col_lib_disk": "Disco",
        "col_lib_actions": "Ações",
        "st_pending": "Pendente",
        "st_sending": "Enviando...",
        "st_done": "Concluído",
        "st_error_more": "✕ Erro — Ver",
        "btn_to_queue": "+ Fila",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [NA FILA]",
        "rpi_not_running_title": "Remote Package Installer Não Detectado",
        "rpi_not_running_msg": (
            "O Remote Package Installer não está em execução neste PlayStation 4.\n\n"
            "Por favor, abra o aplicativo Remote Package Installer no seu PS4 "
            "(ou instale-o, caso ainda não o tenha) e tente enviar novamente."
        ),
        "settings_title": "Configurações do Programa",
        "select_lang_lbl": "Idioma da Interface (Language):",
        "sound_effects_lbl": "🔊 Efeitos sonoros na interface",
        "save_btn": "💾 Salvar Configurações",
        "cancel_btn": "Cancelar",
        "onboarding_title": "⚠️ Atenção — Requisito no PlayStation 4",
        "onboarding_msg": (
            "Atenção: para este programa funcionar, instale e abra o aplicativo "
            "Remote Package Installer no seu PlayStation 4.\n\n"
            "Ao fazer isso, clique no botão abaixo para continuar."
        ),
        "onboarding_btn": "✅ Já instalei e abri o Remote Package Installer — Continuar",
        "factory_reset_btn": "⚠️ Retornar às configurações de fábrica",
        "factory_reset_confirm_title": "Restaurar Configurações de Fábrica",
        "factory_reset_confirm_msg": (
            "Tem certeza que deseja retornar às configurações de fábrica?\n\n"
            "Todos os dados salvos (idioma, pastas, biblioteca e preferências) serão apagados "
            "permanentemente e o programa será reiniciado."
        ),
    },
    "en": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "Searching for PS4 on local network...",
        "scanning_sub": "Scanning local subnet ({ips}) on ports 12801 and 12800...",
        "no_ps4_found": "No PS4 found on the local network",
        "no_ps4_sub": "Make sure the 'Remote PKG Installer' app is open on your PS4 screen\nor choose an option below:",
        "btn_retry_scan": "↻ Scan Again",
        "btn_manual_ip": "⌨ Enter PS4 IP",
        "btn_offline_lib": "📁 Offline Mode",
        "console_ps4": "PS4 Console:",
        "no_ps4_select": "⚠ No PS4 found (Offline Mode)",
        "rescan_select": "↻ Rescan network for PS4...",
        "manual_ip_select": "⌨ Enter PS4 IP manually...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 Folder",
        "refresh_games": "↻ Refresh",
        "settings_btn": "⚙ Settings",
        "rescan_ps4_btn": "📡 Find PS4",
        "send_games": "▶ Send Games (F9)",
        "stop_send": "■ Stop (F9)",
        "queue_title": "Transfer Queue ({count})",
        "clear_queue": "🧹 Clear Queue",
        "empty_queue": "The transfer queue is empty.\nDouble-click any game below to add it to the queue.",
        "col_name": "Game name ▲▼",
        "col_size": "Size ▲▼",
        "col_prog": "Progress",
        "col_speed": "Speed",
        "col_status": "Status ▲▼",
        "col_actions": "Actions",
        "lib_title": "Available Games ({count})",
        "lib_tip": "Double-click: queue  •  F2: rename  •  Del: remove  •  F1: shortcuts",
        "queue_all_btn": "+ Queue All",
        "search_lbl": "🔍",
        "search_placeholder": "Search by game name or Title ID (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "Game name",
        "col_lib_tid": "Title ID / Type",
        "col_lib_size": "Size",
        "col_lib_disk": "Disk",
        "col_lib_actions": "Actions",
        "st_pending": "Pending",
        "st_sending": "Sending...",
        "st_done": "Completed",
        "st_error_more": "✕ Error — View",
        "btn_to_queue": "+ Queue",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [IN QUEUE]",
        "rpi_not_running_title": "Remote Package Installer Not Detected",
        "rpi_not_running_msg": (
            "Remote Package Installer is not currently running on this PlayStation 4.\n\n"
            "Please open the Remote Package Installer application on your PS4 "
            "(or install it if you haven't yet) and try sending again."
        ),
        "settings_title": "Program Settings",
        "select_lang_lbl": "Interface Language:",
        "sound_effects_lbl": "🔊 Interface sound effects",
        "save_btn": "💾 Save Settings",
        "cancel_btn": "Cancel",
        "onboarding_title": "⚠️ Attention — PlayStation 4 Requirement",
        "onboarding_msg": (
            "Attention: for this program to work, please install and open the "
            "Remote Package Installer application on your PlayStation 4.\n\n"
            "Once you have done this, click the button below to continue."
        ),
        "onboarding_btn": "✅ I have installed and opened Remote Package Installer — Continue",
        "factory_reset_btn": "⚠️ Restore Factory Settings",
        "factory_reset_confirm_title": "Confirm Factory Reset",
        "factory_reset_confirm_msg": (
            "Are you sure you want to restore factory settings?\n\n"
            "All saved data (language, folders, library, and preferences) will be permanently "
            "deleted and the program will restart."
        ),
    },
    "es": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "Buscando PS4 en la red local...",
        "scanning_sub": "Escaneando subred local ({ips}) en puertos 12801 y 12800...",
        "no_ps4_found": "No se encontró ninguna PS4 en la red local",
        "no_ps4_sub": "Asegúrate de que 'Remote PKG Installer' esté abierto en tu PS4\no elige una opción:",
        "btn_retry_scan": "↻ Buscar de Nuevo",
        "btn_manual_ip": "⌨ Ingresar IP de PS4",
        "btn_offline_lib": "📁 Modo Offline",
        "console_ps4": "Consola PS4:",
        "no_ps4_select": "⚠ Ninguna PS4 encontrada (Modo Offline)",
        "rescan_select": "↻ Buscar PS4 en la red de nuevo...",
        "manual_ip_select": "⌨ Ingresar IP de PS4 manualmente...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 Carpeta",
        "refresh_games": "↻ Actualizar",
        "settings_btn": "⚙ Ajustes",
        "rescan_ps4_btn": "📡 Buscar PS4",
        "send_games": "▶ Enviar Juegos (F9)",
        "stop_send": "■ Detener (F9)",
        "queue_title": "Cola de Envío ({count})",
        "clear_queue": "🧹 Limpiar Cola",
        "empty_queue": "La cola de envío está vacía.\nHaz doble clic en cualquier juego abajo para añadirlo a la cola.",
        "col_name": "Nombre del juego ▲▼",
        "col_size": "Tamaño ▲▼",
        "col_prog": "Progreso",
        "col_speed": "Velocidad",
        "col_status": "Estado ▲▼",
        "col_actions": "Acciones",
        "lib_title": "Juegos Disponibles ({count})",
        "lib_tip": "Doble clic: cola  •  F2: renombrar  •  Del: quitar  •  F1: atajos",
        "queue_all_btn": "+ Encolar Todos",
        "search_lbl": "🔍",
        "search_placeholder": "Buscar juego por nombre o Title ID (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "Nombre del juego",
        "col_lib_tid": "Title ID / Tipo",
        "col_lib_size": "Tamaño",
        "col_lib_disk": "Disco",
        "col_lib_actions": "Acciones",
        "st_pending": "Pendiente",
        "st_sending": "Enviando...",
        "st_done": "Completado",
        "st_error_more": "✕ Error — Ver",
        "btn_to_queue": "+ Cola",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [EN COLA]",
        "rpi_not_running_title": "Remote Package Installer No Detectado",
        "rpi_not_running_msg": (
            "Remote Package Installer no se está ejecutando en esta PlayStation 4.\n\n"
            "Abre la aplicación Remote Package Installer en tu PS4 "
            "(o instálala si aún no la tienes) e inténtalo de nuevo."
        ),
        "settings_title": "Ajustes del Programa",
        "select_lang_lbl": "Idioma de la Interfaz:",
        "sound_effects_lbl": "🔊 Efectos de sonido en la interfaz",
        "save_btn": "💾 Guardar Ajustes",
        "cancel_btn": "Cancelar",
        "onboarding_title": "⚠️ Atención — Requisito en PlayStation 4",
        "onboarding_msg": (
            "Atención: para que este programa funcione, instala y abre la aplicación "
            "Remote Package Installer en tu PlayStation 4.\n\n"
            "Al hacerlo, haz clic en el botón de abajo para continuar."
        ),
        "onboarding_btn": "✅ Ya instalé y abrí Remote Package Installer — Continuar",
        "factory_reset_btn": "⚠️ Restaurar configuración de fábrica",
        "factory_reset_confirm_title": "Confirmar Restauración de Fábrica",
        "factory_reset_confirm_msg": (
            "¿Seguro que deseas restaurar la configuración de fábrica?\n\n"
            "Todos los datos guardados (idioma, carpetas, biblioteca y preferencias) se borrarán "
            "permanentemente y el programa se reiniciará."
        ),
    },
    "fr": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "Recherche de la PS4 sur le réseau...",
        "scanning_sub": "Analyse du sous-réseau local ({ips}) sur les ports 12801 et 12800...",
        "no_ps4_found": "Aucune PS4 détectée sur le réseau local",
        "no_ps4_sub": "Vérifiez que l'application 'Remote PKG Installer' est ouverte sur votre PS4\nou choisissez une option ci-dessous :",
        "btn_retry_scan": "↻ Rechercher",
        "btn_manual_ip": "⌨ Saisir l'IP",
        "btn_offline_lib": "📁 Mode Hors ligne",
        "console_ps4": "Console PS4 :",
        "no_ps4_select": "⚠ Aucune PS4 détectée (Mode Hors ligne)",
        "rescan_select": "↻ Rechercher à nouveau une PS4...",
        "manual_ip_select": "⌨ Saisir l'IP de la PS4 manuellement...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 Dossier",
        "refresh_games": "↻ Actualiser",
        "settings_btn": "⚙ Paramètres",
        "rescan_ps4_btn": "📡 Chercher PS4",
        "send_games": "▶ Envoyer (F9)",
        "stop_send": "■ Arrêter (F9)",
        "queue_title": "File d'envoi ({count})",
        "clear_queue": "🧹 Vider la file",
        "empty_queue": "La file d'envoi est vide.\nDouble-cliquez sur un jeu ci-dessous pour l'ajouter à la file.",
        "col_name": "Nom du jeu ▲▼",
        "col_size": "Taille ▲▼",
        "col_prog": "Progression",
        "col_speed": "Vitesse",
        "col_status": "Statut ▲▼",
        "col_actions": "Actions",
        "lib_title": "Jeux Disponibles ({count})",
        "lib_tip": "Double-clic : file  •  F2 : renommer  •  Suppr : retirer  •  F1 : raccourcis",
        "queue_all_btn": "+ Tout ajouter",
        "search_lbl": "🔍",
        "search_placeholder": "Rechercher par nom ou Title ID (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "Nom du jeu",
        "col_lib_tid": "Title ID / Type",
        "col_lib_size": "Taille",
        "col_lib_disk": "Disque",
        "col_lib_actions": "Actions",
        "st_pending": "En attente",
        "st_sending": "Envoi...",
        "st_done": "Terminé",
        "st_error_more": "✕ Erreur — Voir",
        "btn_to_queue": "+ File",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [EN FILE]",
        "rpi_not_running_title": "Remote Package Installer Non Détecté",
        "rpi_not_running_msg": (
            "Remote Package Installer n'est pas en cours d'exécution sur cette PlayStation 4.\n\n"
            "Veuillez ouvrir l'application Remote Package Installer sur votre PS4 "
            "(ou l'installer si nécessaire) puis réessayer."
        ),
        "settings_title": "Paramètres du Programme",
        "select_lang_lbl": "Langue de l'interface :",
        "sound_effects_lbl": "🔊 Effets sonores de l'interface",
        "save_btn": "💾 Enregistrer",
        "cancel_btn": "Annuler",
        "onboarding_title": "⚠️ Attention — Prérequis sur PlayStation 4",
        "onboarding_msg": (
            "Attention : pour que ce programme fonctionne, installez et ouvrez l'application "
            "Remote Package Installer sur votre PlayStation 4.\n\n"
            "Une fois cela fait, cliquez sur le bouton ci-dessous pour continuer."
        ),
        "onboarding_btn": "✅ J'ai installé et ouvert Remote Package Installer — Continuer",
        "factory_reset_btn": "⚠️ Rétablir les paramètres d'usine",
        "factory_reset_confirm_title": "Confirmer la réinitialisation d'usine",
        "factory_reset_confirm_msg": (
            "Voulez-vous vraiment rétablir les paramètres d'usine ?\n\n"
            "Toutes les données enregistrées (langue, dossiers, bibliothèque et préférences) "
            "seront définitivement supprimées et le programme redémarrera."
        ),
    },
    "de": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "Suche nach PS4 im lokalen Netzwerk...",
        "scanning_sub": "Scanne lokales Subnetz ({ips}) auf Ports 12801 und 12800...",
        "no_ps4_found": "Keine PS4 im lokalen Netzwerk gefunden",
        "no_ps4_sub": "Stelle sicher, dass 'Remote PKG Installer' auf der PS4 geöffnet ist\noder wähle eine Option:",
        "btn_retry_scan": "↻ Erneut suchen",
        "btn_manual_ip": "⌨ PS4-IP eingeben",
        "btn_offline_lib": "📁 Offline-Modus",
        "console_ps4": "PS4-Konsole:",
        "no_ps4_select": "⚠ Keine PS4 gefunden (Offline-Modus)",
        "rescan_select": "↻ Netzwerk erneut nach PS4 scannen...",
        "manual_ip_select": "⌨ PS4-IP manuell eingeben...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 Ordner",
        "refresh_games": "↻ Aktualisieren",
        "settings_btn": "⚙ Einstellungen",
        "rescan_ps4_btn": "📡 PS4 suchen",
        "send_games": "▶ Spiele senden (F9)",
        "stop_send": "■ Stoppen (F9)",
        "queue_title": "Warteschlange ({count})",
        "clear_queue": "🧹 Leeren",
        "empty_queue": "Die Warteschlange ist leer.\nDoppelklicke unten auf ein Spiel, um es hinzuzufügen.",
        "col_name": "Spielname ▲▼",
        "col_size": "Größe ▲▼",
        "col_prog": "Fortschritt",
        "col_speed": "Tempo",
        "col_status": "Status ▲▼",
        "col_actions": "Aktionen",
        "lib_title": "Verfügbare Spiele ({count})",
        "lib_tip": "Doppelklick: Warteschlange  •  F2: Umbenennen  •  Entf: Entfernen  •  F1: Hilfe",
        "queue_all_btn": "+ Alle einreihen",
        "search_lbl": "🔍",
        "search_placeholder": "Nach Spielname oder Title ID suchen (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "Spielname",
        "col_lib_tid": "Title ID / Typ",
        "col_lib_size": "Größe",
        "col_lib_disk": "Datenträger",
        "col_lib_actions": "Aktionen",
        "st_pending": "Ausstehend",
        "st_sending": "Sende...",
        "st_done": "Abgeschlossen",
        "st_error_more": "✕ Fehler — Details",
        "btn_to_queue": "+ Einreihen",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [IN REIHE]",
        "rpi_not_running_title": "Remote Package Installer Nicht Erkannt",
        "rpi_not_running_msg": (
            "Remote Package Installer läuft derzeit nicht auf dieser PlayStation 4.\n\n"
            "Bitte öffne Remote Package Installer auf deiner PS4 "
            "(oder installiere es zuerst) und versuche es erneut."
        ),
        "settings_title": "Programmeinstellungen",
        "select_lang_lbl": "Sprache der Oberfläche:",
        "sound_effects_lbl": "🔊 Soundeffekte der Oberfläche",
        "save_btn": "💾 Speichern",
        "cancel_btn": "Abbrechen",
        "onboarding_title": "⚠️ Achtung — Voraussetzung auf der PlayStation 4",
        "onboarding_msg": (
            "Achtung: Damit dieses Programm funktioniert, installiere und öffne bitte die App "
            "Remote Package Installer auf deiner PlayStation 4.\n\n"
            "Klicke danach auf die Schaltfläche unten, um fortzufahren."
        ),
        "onboarding_btn": "✅ Remote Package Installer ist installiert und geöffnet — Weiter",
        "factory_reset_btn": "⚠️ Werkseinstellungen wiederherstellen",
        "factory_reset_confirm_title": "Werkseinstellungen bestätigen",
        "factory_reset_confirm_msg": (
            "Möchtest du wirklich auf die Werkseinstellungen zurücksetzen?\n\n"
            "Alle gespeicherten Daten (Sprache, Ordner, Bibliothek und Einstellungen) werden "
            "dauerhaft gelöscht und das Programm wird neu gestartet."
        ),
    },
    "it": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "Ricerca PS4 nella rete locale...",
        "scanning_sub": "Scansione sottorete locale ({ips}) sulle porte 12801 e 12800...",
        "no_ps4_found": "Nessuna PS4 trovata nella rete locale",
        "no_ps4_sub": "Verifica che 'Remote PKG Installer' sia aperto sulla PS4\no scegli un'opzione:",
        "btn_retry_scan": "↻ Cerca di nuovo",
        "btn_manual_ip": "⌨ Inserisci IP PS4",
        "btn_offline_lib": "📁 Modalità Offline",
        "console_ps4": "Console PS4:",
        "no_ps4_select": "⚠ Nessuna PS4 trovata (Modalità Offline)",
        "rescan_select": "↻ Cerca di nuovo PS4 in rete...",
        "manual_ip_select": "⌨ Inserisci IP PS4 manualmente...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 Cartella",
        "refresh_games": "↻ Aggiorna",
        "settings_btn": "⚙ Impostazioni",
        "rescan_ps4_btn": "📡 Cerca PS4",
        "send_games": "▶ Invia Giochi (F9)",
        "stop_send": "■ Ferma (F9)",
        "queue_title": "Coda di Invio ({count})",
        "clear_queue": "🧹 Pulisci Coda",
        "empty_queue": "La coda di invio è vuota.\nFai doppio clic su un gioco qui sotto per aggiungerlo alla coda.",
        "col_name": "Nome del gioco ▲▼",
        "col_size": "Dimensione ▲▼",
        "col_prog": "Progresso",
        "col_speed": "Velocità",
        "col_status": "Stato ▲▼",
        "col_actions": "Azioni",
        "lib_title": "Giochi Disponibili ({count})",
        "lib_tip": "Doppio clic: coda  •  F2: rinomina  •  Canc: rimuovi  •  F1: scorciatoie",
        "queue_all_btn": "+ Accoda Tutti",
        "search_lbl": "🔍",
        "search_placeholder": "Cerca per nome o Title ID (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "Nome del gioco",
        "col_lib_tid": "Title ID / Tipo",
        "col_lib_size": "Dimensione",
        "col_lib_disk": "Disco",
        "col_lib_actions": "Azioni",
        "st_pending": "In attesa",
        "st_sending": "Invio...",
        "st_done": "Completato",
        "st_error_more": "✕ Errore — Vedi",
        "btn_to_queue": "+ Coda",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [IN CODA]",
        "rpi_not_running_title": "Remote Package Installer Non Rilevato",
        "rpi_not_running_msg": (
            "Remote Package Installer non è in esecuzione su questa PlayStation 4.\n\n"
            "Apri l'applicazione Remote Package Installer sulla tua PS4 "
            "(o installala se non l'hai ancora fatto) e riprova."
        ),
        "settings_title": "Impostazioni del Programma",
        "select_lang_lbl": "Lingua dell'interfaccia:",
        "sound_effects_lbl": "🔊 Effetti sonori dell'interfaccia",
        "save_btn": "💾 Salva",
        "cancel_btn": "Annulla",
        "onboarding_title": "⚠️ Attenzione — Requisito su PlayStation 4",
        "onboarding_msg": (
            "Attenzione: affinché questo programma funzioni, installa e apri l'applicazione "
            "Remote Package Installer sulla tua PlayStation 4.\n\n"
            "Fatto ciò, clicca sul pulsante qui sotto per continuare."
        ),
        "onboarding_btn": "✅ Ho installato e aperto Remote Package Installer — Continua",
        "factory_reset_btn": "⚠️ Ripristina impostazioni di fabbrica",
        "factory_reset_confirm_title": "Conferma Ripristino di Fabbrica",
        "factory_reset_confirm_msg": (
            "Sei sicuro di voler ripristinare le impostazioni di fabbrica?\n\n"
            "Tutti i dati salvati (lingua, cartelle, libreria e preferenze) verranno eliminati "
            "definitivamente e il programma verrà riavviato."
        ),
    },
    "ru": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "Поиск PS4 в локальной сети...",
        "scanning_sub": "Сканирование подсети ({ips}) на портах 12801 и 12800...",
        "no_ps4_found": "PS4 не найдена в локальной сети",
        "no_ps4_sub": "Убедитесь, что 'Remote PKG Installer' открыт на экране PS4,\nили выберите один из вариантов ниже:",
        "btn_retry_scan": "↻ Повторить поиск",
        "btn_manual_ip": "⌨ Ввести IP PS4",
        "btn_offline_lib": "📁 Офлайн-режим",
        "console_ps4": "Консоль PS4:",
        "no_ps4_select": "⚠ PS4 не найдена (Офлайн-режим)",
        "rescan_select": "↻ Повторить поиск PS4 в сети...",
        "manual_ip_select": "⌨ Ввести IP PS4 вручную...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 Папка",
        "refresh_games": "↻ Обновить",
        "settings_btn": "⚙ Настройки",
        "rescan_ps4_btn": "📡 Найти PS4",
        "send_games": "▶ Отправить (F9)",
        "stop_send": "■ Стоп (F9)",
        "queue_title": "Очередь ({count})",
        "clear_queue": "🧹 Очистить",
        "empty_queue": "Очередь отправки пуста.\nДважды щелкните по игре ниже, чтобы добавить ее в очередь.",
        "col_name": "Название игры ▲▼",
        "col_size": "Размер ▲▼",
        "col_prog": "Прогресс",
        "col_speed": "Скорость",
        "col_status": "Статус ▲▼",
        "col_actions": "Действия",
        "lib_title": "Доступные игры ({count})",
        "lib_tip": "Двойной клик: в очередь  •  F2: переим.  •  Del: удалить  •  F1: клавиши",
        "queue_all_btn": "+ Все в очередь",
        "search_lbl": "🔍",
        "search_placeholder": "Поиск по названию или Title ID (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "Название игры",
        "col_lib_tid": "Title ID / Тип",
        "col_lib_size": "Размер",
        "col_lib_disk": "Диск",
        "col_lib_actions": "Действия",
        "st_pending": "Ожидание",
        "st_sending": "Отправка...",
        "st_done": "Готово",
        "st_error_more": "✕ Ошибка — Подробнее",
        "btn_to_queue": "+ В очередь",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [В ОЧЕРЕДИ]",
        "rpi_not_running_title": "Remote Package Installer не обнаружен",
        "rpi_not_running_msg": (
            "Remote Package Installer не запущен на этой PlayStation 4.\n\n"
            "Откройте приложение Remote Package Installer на вашей PS4 "
            "(или установите его) и повторите попытку."
        ),
        "settings_title": "Настройки программы",
        "select_lang_lbl": "Язык интерфейса:",
        "sound_effects_lbl": "🔊 Звуковые эффекты интерфейса",
        "save_btn": "💾 Сохранить",
        "cancel_btn": "Отмена",
        "onboarding_title": "⚠️ Внимание — Требование для PlayStation 4",
        "onboarding_msg": (
            "Внимание: для работы этой программы установите и откройте приложение "
            "Remote Package Installer на вашей PlayStation 4.\n\n"
            "Сделав это, нажмите кнопку ниже, чтобы продолжить."
        ),
        "onboarding_btn": "✅ Я установил и открыл Remote Package Installer — Продолжить",
        "factory_reset_btn": "⚠️ Сбросить к заводским настройкам",
        "factory_reset_confirm_title": "Подтверждение сброса настроек",
        "factory_reset_confirm_msg": (
            "Вы уверены, что хотите выполнить сброс к заводским настройкам?\n\n"
            "Все сохраненные данные (язык, папки, библиотека и настройки) будут безвозвратно "
            "удалены, и программа перезапустится."
        ),
    },
    "ar": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "جاري البحث عن PS4 في الشبكة المحلية...",
        "scanning_sub": "فحص الشبكة الفرعية ({ips}) على المنافذ 12801 و 12800...",
        "no_ps4_found": "لم يتم العثور على PS4 في الشبكة المحلية",
        "no_ps4_sub": "تأكد من فتح تطبيق 'Remote PKG Installer' على شاشة PS4\nأو اختر أحد الخيارات أدناه:",
        "btn_retry_scan": "↻ إعادة البحث",
        "btn_manual_ip": "⌨ إدخال IP",
        "btn_offline_lib": "📁 وضع عدم الاتصال",
        "console_ps4": "جهاز PS4:",
        "no_ps4_select": "⚠ لم يتم العثور على PS4 (وضع عدم الاتصال)",
        "rescan_select": "↻ إعادة البحث عن PS4 في الشبكة...",
        "manual_ip_select": "⌨ إدخال عنوان IP لجهاز PS4 يدوياً...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 مجلد",
        "refresh_games": "↻ تحديث",
        "settings_btn": "⚙ الإعدادات",
        "rescan_ps4_btn": "📡 بحث PS4",
        "send_games": "▶ إرسال (F9)",
        "stop_send": "■ إيقاف (F9)",
        "queue_title": "قائمة الإرسال ({count})",
        "clear_queue": "🧹 مسح القائمة",
        "empty_queue": "قائمة الإرسال فارغة.\nانقر مرتين على أي لعبة بالأسفل لإضافتها إلى القائمة.",
        "col_name": "اسم اللعبة ▲▼",
        "col_size": "الحجم ▲▼",
        "col_prog": "التقدم",
        "col_speed": "السرعة",
        "col_status": "الحالة ▲▼",
        "col_actions": "إجراءات",
        "lib_title": "الألعاب المتاحة ({count})",
        "lib_tip": "نقر مزدوج: للقائمة  •  F2: تسمية  •  Del: حذف  •  F1: اختصارات",
        "queue_all_btn": "+ إضافة الكل",
        "search_lbl": "🔍",
        "search_placeholder": "بحث بالاسم أو Title ID (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "اسم اللعبة",
        "col_lib_tid": "Title ID / النوع",
        "col_lib_size": "الحجم",
        "col_lib_disk": "القرص",
        "col_lib_actions": "إجراءات",
        "st_pending": "قيد الانتظار",
        "st_sending": "جاري الإرسال...",
        "st_done": "مكتمل",
        "st_error_more": "✕ خطأ — عرض",
        "btn_to_queue": "+ للقائمة",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [في القائمة]",
        "rpi_not_running_title": "لم يتم اكتشاف Remote Package Installer",
        "rpi_not_running_msg": (
            "تطبيق Remote Package Installer لا يعمل حالياً على جهاز PlayStation 4 هذا.\n\n"
            "يرجى فتح تطبيق Remote Package Installer على جهاز PS4 "
            "(أو تثبيته أولاً) ثم المحاولة مرة أخرى."
        ),
        "settings_title": "إعدادات البرنامج",
        "select_lang_lbl": "لغة الواجهة (Language):",
        "sound_effects_lbl": "🔊 المؤثرات الصوتية للواجهة",
        "save_btn": "💾 حفظ الإعدادات",
        "cancel_btn": "إلغاء",
        "onboarding_title": "⚠️ تنبيه — متطلبات جهاز PlayStation 4",
        "onboarding_msg": (
            "تنبيه: لكي يعمل هذا البرنامج، يرجى تثبيت وفتح تطبيق "
            "Remote Package Installer على جهاز PlayStation 4.\n\n"
            "بعد القيام بذلك، انقر على الزر أدناه للمتابعة."
        ),
        "onboarding_btn": "✅ لقد قمت بتثبيت وفتح Remote Package Installer — متابعة",
        "factory_reset_btn": "⚠️ استعادة إعدادات المصنع",
        "factory_reset_confirm_title": "تأكيد استعادة إعدادات المصنع",
        "factory_reset_confirm_msg": (
            "هل أنت متأكد من رغبتك في استعادة إعدادات المصنع؟\n\n"
            "سيتم مسح جميع البيانات المحفوظة (اللغة، المجلدات، المكتبة والتفضيلات) نهائياً "
            "وسيتم إعادة تشغيل البرنامج."
        ),
    },
    "hi": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "लोकल नेटवर्क पर PS4 खोजा जा रहा है...",
        "scanning_sub": "पोर्ट 12801 और 12800 पर लोकल सबनेट ({ips}) स्कैन हो रहा है...",
        "no_ps4_found": "लोकल नेटवर्क पर कोई PS4 नहीं मिला",
        "no_ps4_sub": "सुनिश्चित करें कि आपके PS4 पर 'Remote PKG Installer' ऐप खुला है\nया नीचे दिए गए विकल्पों में से चुनें:",
        "btn_retry_scan": "↻ फिर से खोजें",
        "btn_manual_ip": "⌨ PS4 IP दर्ज करें",
        "btn_offline_lib": "📁 ऑफ़लाइन मोड",
        "console_ps4": "PS4 कंसोल:",
        "no_ps4_select": "⚠ कोई PS4 नहीं मिला (ऑफ़लाइन मोड)",
        "rescan_select": "↻ नेटवर्क पर फिर से PS4 खोजें...",
        "manual_ip_select": "⌨ मैन्युअल रूप से PS4 IP दर्ज करें...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 फ़ोल्डर",
        "refresh_games": "↻ रिफ्रेश",
        "settings_btn": "⚙ सेटिंग्स",
        "rescan_ps4_btn": "📡 PS4 खोजें",
        "send_games": "▶ भेजें (F9)",
        "stop_send": "■ रोकें (F9)",
        "queue_title": "कतार ({count})",
        "clear_queue": "🧹 साफ़ करें",
        "empty_queue": "भेजने की कतार खाली है।\nकतार में जोड़ने के लिए नीचे किसी भी गेम पर डबल-क्लिक करें।",
        "col_name": "गेम का नाम ▲▼",
        "col_size": "आकार ▲▼",
        "col_prog": "प्रगति",
        "col_speed": "गति",
        "col_status": "स्थिति ▲▼",
        "col_actions": "कार्य",
        "lib_title": "उपलब्ध गेम्स ({count})",
        "lib_tip": "डबल-क्लिक: कतार  •  F2: नाम बदलें  •  Del: हटाएं  •  F1: शॉर्टकट",
        "queue_all_btn": "+ सभी जोड़ें",
        "search_lbl": "🔍",
        "search_placeholder": "नाम या Title ID से खोजें (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "गेम का नाम",
        "col_lib_tid": "Title ID / प्रकार",
        "col_lib_size": "आकार",
        "col_lib_disk": "डिस्क",
        "col_lib_actions": "कार्य",
        "st_pending": "लंबित",
        "st_sending": "भेजा जा रहा है...",
        "st_done": "पूर्ण",
        "st_error_more": "✕ त्रुटि — देखें",
        "btn_to_queue": "+ कतार",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [कतार में]",
        "rpi_not_running_title": "Remote Package Installer नहीं मिला",
        "rpi_not_running_msg": (
            "इस PlayStation 4 पर Remote Package Installer अभी चालू नहीं है।\n\n"
            "कृपया अपने PS4 पर Remote Package Installer ऐप खोलें "
            "(या यदि इंस्टॉल नहीं है तो इंस्टॉल करें) और फिर से प्रयास करें।"
        ),
        "settings_title": "प्रोग्राम सेटिंग्स",
        "select_lang_lbl": "इंटरफ़ेस भाषा (Language):",
        "sound_effects_lbl": "🔊 इंटरफ़ेस ध्वनि प्रभाव",
        "save_btn": "💾 सेटिंग्स सहेजें",
        "cancel_btn": "रद्द करें",
        "onboarding_title": "⚠️ ध्यान दें — PlayStation 4 आवश्यकता",
        "onboarding_msg": (
            "ध्यान दें: इस प्रोग्राम के काम करने के लिए, कृपया अपने PlayStation 4 पर "
            "Remote Package Installer एप्लिकेशन इंस्टॉल करें और खोलें।\n\n"
            "ऐसा करने के बाद, आगे बढ़ने के लिए नीचे दिए गए बटन पर क्लिक करें।"
        ),
        "onboarding_btn": "✅ मैंने Remote Package Installer इंस्टॉल और ओपन कर लिया है — आगे बढ़ें",
        "factory_reset_btn": "⚠️ फ़ैक्टरी सेटिंग्स रीसेट करें",
        "factory_reset_confirm_title": "फ़ैक्टरी रीसेट की पुष्टि करें",
        "factory_reset_confirm_msg": (
            "क्या आप वाकई फ़ैक्टरी सेटिंग्स पर वापस जाना चाहते हैं?\n\n"
            "सभी सहेजे गए डेटा (भाषा, फ़ोल्डर, लाइब्रेरी और प्राथमिकताएँ) स्थायी रूप से हटा दिए जाएंगे "
            "और प्रोग्राम पुनः आरंभ होगा।"
        ),
    },
    "zh": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "正在局域网中搜索 PS4...",
        "scanning_sub": "正在扫描本地子网 ({ips}) 端口 12801 和 12800...",
        "no_ps4_found": "未在局域网中找到 PS4",
        "no_ps4_sub": "请确保 PS4 屏幕上已打开 'Remote PKG Installer' 应用\n或选择以下选项：",
        "btn_retry_scan": "↻ 重新搜索",
        "btn_manual_ip": "⌨ 输入 PS4 IP",
        "btn_offline_lib": "📁 离线模式",
        "console_ps4": "PS4 主机:",
        "no_ps4_select": "⚠ 未找到 PS4 (离线模式)",
        "rescan_select": "↻ 重新在网络中搜索 PS4...",
        "manual_ip_select": "⌨ 手动输入 PS4 IP...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 文件夹",
        "refresh_games": "↻ 刷新",
        "settings_btn": "⚙ 设置",
        "rescan_ps4_btn": "📡 搜索 PS4",
        "send_games": "▶ 发送游戏 (F9)",
        "stop_send": "■ 停止 (F9)",
        "queue_title": "发送队列 ({count})",
        "clear_queue": "🧹 清空队列",
        "empty_queue": "发送队列为空。\n双击下方任意游戏即可将其加入队列。",
        "col_name": "游戏名称 ▲▼",
        "col_size": "大小 ▲▼",
        "col_prog": "进度",
        "col_speed": "速度",
        "col_status": "状态 ▲▼",
        "col_actions": "操作",
        "lib_title": "可用游戏 ({count})",
        "lib_tip": "双击: 加入队列  •  F2: 重命名  •  Del: 移除  •  F1: 快捷键",
        "queue_all_btn": "+ 全部加入",
        "search_lbl": "🔍",
        "search_placeholder": "按名称或 Title ID 搜索 (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "游戏名称",
        "col_lib_tid": "Title ID / 类型",
        "col_lib_size": "大小",
        "col_lib_disk": "磁盘",
        "col_lib_actions": "操作",
        "st_pending": "等待中",
        "st_sending": "发送中...",
        "st_done": "已完成",
        "st_error_more": "✕ 错误 — 查看",
        "btn_to_queue": "+ 队列",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [队列中]",
        "rpi_not_running_title": "未检测到 Remote Package Installer",
        "rpi_not_running_msg": (
            "此 PlayStation 4 当前未运行 Remote Package Installer。\n\n"
            "请在 PS4 上打开 Remote Package Installer 应用程序"
            "（如果尚未安装，请先安装），然后重试。"
        ),
        "settings_title": "程序设置",
        "select_lang_lbl": "界面语言 (Language):",
        "sound_effects_lbl": "🔊 界面音效",
        "save_btn": "💾 保存设置",
        "cancel_btn": "取消",
        "onboarding_title": "⚠️ 注意 — PlayStation 4 运行要求",
        "onboarding_msg": (
            "注意：要使本程序正常工作，请先在您的 PlayStation 4 上安装并打开 "
            "Remote Package Installer 应用程序。\n\n"
            "完成后，请点击下方按钮继续。"
        ),
        "onboarding_btn": "✅ 我已安装并打开 Remote Package Installer — 继续",
        "factory_reset_btn": "⚠️ 恢复出厂设置",
        "factory_reset_confirm_title": "确认恢复出厂设置",
        "factory_reset_confirm_msg": (
            "确定要恢复出厂设置吗？\n\n"
            "所有保存的数据（语言、文件夹、游戏库和偏好设置）将被永久删除，"
            "程序将会重新启动。"
        ),
    },
    "ja": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "ローカルネットワーク上のPS4を検索中...",
        "scanning_sub": "ローカルサブネット ({ips}) のポート 12801 / 12800 をスキャン中...",
        "no_ps4_found": "ネットワーク上にPS4が見つかりません",
        "no_ps4_sub": "PS4で『Remote PKG Installer』が開いていることを確認するか、\n以下のオプションを選択してください：",
        "btn_retry_scan": "↻ 再検索",
        "btn_manual_ip": "⌨ IPを入力",
        "btn_offline_lib": "📁 オフラインモード",
        "console_ps4": "PS4本体:",
        "no_ps4_select": "⚠ PS4が見つかりません (オフライン)",
        "rescan_select": "↻ ネットワーク上のPS4を再検索...",
        "manual_ip_select": "⌨ PS4のIPアドレスを手動入力...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 フォルダ",
        "refresh_games": "↻ 更新",
        "settings_btn": "⚙ 設定",
        "rescan_ps4_btn": "📡 PS4検索",
        "send_games": "▶ 送信開始 (F9)",
        "stop_send": "■ 停止 (F9)",
        "queue_title": "送信キュー ({count})",
        "clear_queue": "🧹 クリア",
        "empty_queue": "送信キューは空です。\n下のゲームをダブルクリックするとキューに追加されます。",
        "col_name": "ゲーム名 ▲▼",
        "col_size": "サイズ ▲▼",
        "col_prog": "進行状況",
        "col_speed": "速度",
        "col_status": "状態 ▲▼",
        "col_actions": "操作",
        "lib_title": "利用可能なゲーム ({count})",
        "lib_tip": "ダブルクリック: キュー  •  F2: 名前変更  •  Del: 削除  •  F1: ショートカット",
        "queue_all_btn": "+ すべて追加",
        "search_lbl": "🔍",
        "search_placeholder": "ゲーム名または Title ID で検索 (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "ゲーム名",
        "col_lib_tid": "Title ID / 種類",
        "col_lib_size": "サイズ",
        "col_lib_disk": "ディスク",
        "col_lib_actions": "操作",
        "st_pending": "待機中",
        "st_sending": "送信中...",
        "st_done": "完了",
        "st_error_more": "✕ エラー — 詳細",
        "btn_to_queue": "+ キュー",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [キュー内]",
        "rpi_not_running_title": "Remote Package Installer が検出されません",
        "rpi_not_running_msg": (
            "この PlayStation 4 で Remote Package Installer が起動していません。\n\n"
            "PS4で Remote Package Installer アプリを開くか（未インストールの場合は"
            "インストールして）、もう一度お試しください。"
        ),
        "settings_title": "プログラム設定",
        "select_lang_lbl": "表示言語 (Language):",
        "sound_effects_lbl": "🔊 インターフェース効果音",
        "save_btn": "💾 設定を保存",
        "cancel_btn": "キャンセル",
        "onboarding_title": "⚠️ ご注意 — PlayStation 4 での事前準備",
        "onboarding_msg": (
            "ご注意：このプログラムを動作させるには、PlayStation 4 に "
            "Remote Package Installer アプリをインストールして起動してください。\n\n"
            "準備ができたら、下のボタンをクリックして続行してください。"
        ),
        "onboarding_btn": "✅ Remote Package Installer を起動しました — 続行",
        "factory_reset_btn": "⚠️ 初期設定に戻す",
        "factory_reset_confirm_title": "初期化の確認",
        "factory_reset_confirm_msg": (
            "本当に初期設定（出荷時設定）に戻しますか？\n\n"
            "保存されたすべてのデータ（言語、フォルダ、ライブラリ、設定）が完全に削除され、"
            "プログラムが再起動します。"
        ),
    },
    "ko": {
        "app_title": "PS4 PKG Streamer",
        "searching_ps4": "로컬 네트워크에서 PS4 검색 중...",
        "scanning_sub": "포트 12801 및 12800에서 로컬 서브넷 ({ips}) 스캔 중...",
        "no_ps4_found": "로컬 네트워크에서 PS4를 찾을 수 없습니다",
        "no_ps4_sub": "PS4 화면에 'Remote PKG Installer' 앱이 열려 있는지 확인하거나\n아래 옵션을 선택하세요:",
        "btn_retry_scan": "↻ 다시 검색",
        "btn_manual_ip": "⌨ IP 입력",
        "btn_offline_lib": "📁 오프라인 모드",
        "console_ps4": "PS4 콘솔:",
        "no_ps4_select": "⚠ PS4를 찾을 수 없음 (오프라인 모드)",
        "rescan_select": "↻ 네트워크에서 PS4 다시 검색...",
        "manual_ip_select": "⌨ PS4 IP 수동 입력...",
        "add_pkg": "+ PKG",
        "add_folder": "📁 폴더",
        "refresh_games": "↻ 새로고침",
        "settings_btn": "⚙ 설정",
        "rescan_ps4_btn": "📡 PS4 찾기",
        "send_games": "▶ 전송 (F9)",
        "stop_send": "■ 중지 (F9)",
        "queue_title": "전송 대기열 ({count})",
        "clear_queue": "🧹 비우기",
        "empty_queue": "전송 대기열이 비어 있습니다.\n아래 게임을 더블 클릭하면 대기열에 추가됩니다.",
        "col_name": "게임 이름 ▲▼",
        "col_size": "크기 ▲▼",
        "col_prog": "진행률",
        "col_speed": "속도",
        "col_status": "상태 ▲▼",
        "col_actions": "작업",
        "lib_title": "사용 가능한 게임 ({count})",
        "lib_tip": "더블 클릭: 대기열  •  F2: 이름 변경  •  Del: 삭제  •  F1: 단축키",
        "queue_all_btn": "+ 모두 추가",
        "search_lbl": "🔍",
        "search_placeholder": "이름 또는 Title ID 검색 (Ctrl+F)...",
        "clear_search": "✕",
        "col_lib_name": "게임 이름",
        "col_lib_tid": "Title ID / 유형",
        "col_lib_size": "크기",
        "col_lib_disk": "디스크",
        "col_lib_actions": "작업",
        "st_pending": "대기 중",
        "st_sending": "전송 중...",
        "st_done": "완료됨",
        "st_error_more": "✕ 오류 — 보기",
        "btn_to_queue": "+ 대기열",
        "btn_rename": "✎",
        "btn_remove": "🗑",
        "tag_in_queue": " [대기열]",
        "rpi_not_running_title": "Remote Package Installer가 감지되지 않음",
        "rpi_not_running_msg": (
            "이 PlayStation 4에서 Remote Package Installer가 실행되고 있지 않습니다.\n\n"
            "PS4에서 Remote Package Installer 앱을 열거나(설치되지 않은 경우 설치 후) "
            "다시 시도해 주세요."
        ),
        "settings_title": "프로그램 설정",
        "select_lang_lbl": "인터페이스 언어 (Language):",
        "sound_effects_lbl": "🔊 인터페이스 효과음",
        "save_btn": "💾 설정 저장",
        "cancel_btn": "취소",
        "onboarding_title": "⚠️ 주의 — PlayStation 4 필수 요구 사항",
        "onboarding_msg": (
            "주의: 이 프로그램이 작동하려면 PlayStation 4에 "
            "Remote Package Installer 애플리케이션을 설치하고 열어 두어야 합니다.\n\n"
            "준비가 완료되면 아래 버튼을 클릭하여 계속하세요."
        ),
        "onboarding_btn": "✅ Remote Package Installer를 설치하고 열었습니다 — 계속",
        "factory_reset_btn": "⚠️ 공장 초기화 (기본 설정 복원)",
        "factory_reset_confirm_title": "공장 초기화 확인",
        "factory_reset_confirm_msg": (
            "정말로 공장 초기화를 진행하시겠습니까?\n\n"
            "저장된 모든 데이터(언어, 폴더, 라이브러리 및 설정)가 영구적으로 삭제되며 "
            "프로그램이 다시 시작됩니다."
        ),
    },
}

# Mapa completo de erros do PS4 / Remote PKG Installer traduzido com soluções práticas.
ERROR_CATALOG = {
    "80990088": {
        "title": "Jogo já instalado ou instalação anterior interrompida (0x80990088)",
        "desc": (
            "Este jogo já está instalado no PS4 ou uma tentativa anterior de instalação "
            "foi interrompida no meio do caminho."
        ),
        "solution": (
            "1. No PS4, verifique em 'Notificações' se há um download travado/pendente deste jogo e cancele-o.\n"
            "2. Se o jogo já estiver instalado na tela inicial do PS4, apague-o (Options -> Excluir).\n"
            "3. Volte aqui e clique em 'Tentar Novamente' para reenviar."
        ),
    },
    "80990085": {
        "title": "Tarefa duplicada ou em andamento no PS4 (0x80990085)",
        "desc": "O PS4 já possui uma tarefa de instalação ativa ou pendente para este mesmo pacote.",
        "solution": (
            "Verifique a aba 'Notificações' no PS4. Aguarde a tarefa atual terminar ou "
            "cancele-a (Options -> Cancelar e Excluir) antes de enviar novamente."
        ),
    },
    "80990004": {
        "title": "Espaço livre insuficiente no PS4 (0x80990004)",
        "desc": "O HD interno (ou externo) do PS4 não tem espaço livre suficiente para instalar este pacote.",
        "solution": (
            "Apague jogos antigos ou capturas de vídeo no PS4 (Configurações -> Armazenamento) "
            "para liberar pelo menos o dobro do tamanho do PKG ou o espaço exigido e tente novamente."
        ),
    },
    "80990014": {
        "title": "Jogo Base ausente ou incompatibilidade de região (0x80990014)",
        "desc": (
            "Este arquivo é uma Atualização (Patch) ou DLC, mas o Jogo Base correspondente "
            "não está instalado no PS4 (ou possui outro código CUSA)."
        ),
        "solution": (
            "Certifique-se de enviar e instalar primeiro o PKG do Jogo Base com o mesmo Title ID (CUSA) "
            "antes de enviar atualizações ou DLCs. Use a ordenação 'Jogo Base -> Updates'."
        ),
    },
    "80990015": {
        "title": "Versão do sistema ou assinatura do fPKG incompatível (0x80990015)",
        "desc": "O pacote exige um firmware maior que o do seu PS4 (falta Backport) ou o fPKG está corrompido.",
        "solution": (
            "Se o seu PS4 estiver em firmware mais antigo (ex: 5.05 / 6.72 / 9.00), instale o patch "
            "de Backport correspondente ao seu firmware."
        ),
    },
    "80431001": {
        "title": "Falha de conexão do PS4 com o PC (0x80431001)",
        "desc": "O PS4 não conseguiu conectar ao servidor HTTP do seu computador para baixar o PKG.",
        "solution": (
            "1. Verifique se o PC e o PS4 estão na mesma rede local (Wi-Fi/Cabo).\n"
            "2. No Firewall do Windows, permita conexões de entrada para o Python (python.exe) em redes privadas.\n"
            "3. Certifique-se de que nenhum antivírus ou VPN está bloqueando a porta local."
        ),
    },
    "0_BYTES": {
        "title": "Arquivo PKG vazio (0 Bytes)",
        "desc": "O arquivo .pkg no seu computador tem 0 bytes (provavelmente um download incompleto ou corrompido).",
        "solution": (
            "Baixe ou gere o arquivo .pkg novamente e clique em 'Atualizar jogos' (F5), "
            "ou remova este item da lista."
        ),
    },
    "MISSING_FILE": {
        "title": "Arquivo não encontrado no computador",
        "desc": "O arquivo .pkg foi movido, renomeado fora do programa ou o HD externo foi desconectado.",
        "solution": (
            "Reconecte a unidade onde o arquivo está salvo ou clique em 'Atualizar jogos' (F5) "
            "para sincronizar a biblioteca."
        ),
    },
    "INVALID_PKG": {
        "title": "Formato de arquivo inválido (Não é um PKG de PS4)",
        "desc": "O arquivo selecionado não possui o cabeçalho oficial de pacote do PS4 (\\x7fCNT).",
        "solution": (
            "Verifique se o arquivo não é uma ISO ou arquivo compactado (.rar/.zip) renomeado para .pkg. "
            "Se for um jogo de PS2, converta-o primeiro no PS2-FPKG."
        ),
    },
}


def explain_ps4_error(raw_code: str, raw_msg: str = "") -> dict:
    """Translate raw PS4/HTTP error codes or messages into structured Portuguese guidance."""
    combined = f"{raw_code} {raw_msg}".upper()
    for code, info in ERROR_CATALOG.items():
        if code in combined:
            return info
        try:
            if len(code) == 8 and all(c in "0123456789ABCDEF" for c in code):
                unsigned_val = int(code, 16)
                signed_val = unsigned_val - 0x100000000 if unsigned_val >= 0x80000000 else unsigned_val
                if str(unsigned_val) in combined or str(signed_val) in combined:
                    return info
        except ValueError:
            pass

    lower = f"{raw_code} {raw_msg}".lower()
    if "already installed" in lower:
        return ERROR_CATALOG["80990088"]
    if "header" in lower or "entry table" in lower or "param.sfo" in lower or "get file size" in lower:
        return ERROR_CATALOG["80431001"]
    if "invalid package" in lower:
        return ERROR_CATALOG["INVALID_PKG"]
    if "timed out" in lower or "timeout" in lower or "connection refused" in lower or "unreachable" in lower:
        return {
            "title": "Sem resposta do Remote PKG Installer no PS4",
            "desc": f"O PS4 parou de responder durante a comunicação ({raw_msg or raw_code}).",
            "solution": (
                "1. Verifique se o aplicativo 'Remote PKG Installer' continua aberto na tela do PS4 "
                "(ele não pode ficar minimizado em segundo plano).\n"
                "2. Caso o app tenha travado no PS4, feche-o, abra novamente e clique em 'Tentar Novamente'."
            ),
        }

    return {
        "title": f"Erro na Instalação ({raw_code or 'Desconhecido'})",
        "desc": (
            f"O PS4 reportou uma falha durante o processamento do pacote: "
            f"{raw_msg or raw_code or 'Erro não especificado'}."
        ),
        "solution": (
            "1. Verifique se o Remote PKG Installer está aberto na tela principal do PS4.\n"
            "2. Confira em 'Notificações' no PS4 se há alguma instalação presa e exclua-a.\n"
            "3. Verifique se há espaço livre no HD do console e tente enviar novamente."
        ),
    }


def get_local_ip(target_ip: str = DEFAULT_PS4_IP, target_port: int = 12801) -> str:
    """Return the local LAN IP address used to reach the PS4."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect((target_ip, target_port))
        return sock.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        sock.close()


def get_local_ipv4_addresses() -> list:
    """Return deduplicated local non-loopback/non-APIPA IPv4 addresses."""
    candidates = []
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        candidates.append(sock.getsockname()[0])
    except Exception:
        pass
    finally:
        sock.close()

    try:
        _, _, host_ips = socket.gethostbyname_ex(socket.gethostname())
        candidates.extend(host_ips)
    except Exception:
        pass

    result = []
    seen = set()
    for ip in candidates:
        if not ip or ip.startswith("127."):
            continue
        if ip not in seen:
            seen.add(ip)
            result.append(ip)
    return result


def get_nic_link_speed_mbps(local_ip: str) -> int:
    """Return the negotiated link speed in Mbps for the NIC owning local_ip, or 0 if unknown."""
    if not psutil or not local_ip:
        return 0
    try:
        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        for iface, addr_list in addrs.items():
            for addr in addr_list:
                if getattr(addr, "family", None) == socket.AF_INET and addr.address == local_ip:
                    st = stats.get(iface)
                    if st and st.isup and st.speed > 0:
                        return int(st.speed)
    except Exception:
        pass
    return 0


def probe_ps4_endpoint(ip: str, port: int, tcp_timeout: float = 0.40) -> dict | None:
    """Probe ip:port for a running PS4 Remote PKG Installer (v3.58 on 12801 or flatz on 12800)."""
    try:
        with socket.create_connection((ip, port), timeout=tcp_timeout):
            pass
    except OSError:
        return None

    # Port 12801 typically serves the web UI on GET /; port 12800 may return 404/405 on GET /
    try:
        req = urllib.request.Request(f"http://{ip}:{port}/", method="GET")
        with urllib.request.urlopen(req, timeout=1.2) as resp:
            body = resp.read(8192).decode("utf-8", errors="ignore").lower()
            label = "RPI v3.58" if "remote pkg installer" in body else f"RPI :{port}"
            return {"ip": ip, "port": port, "url": f"http://{ip}:{port}", "label": label}
    except urllib.error.HTTPError as http_err:
        if port in RPI_PORTS and http_err.code in (200, 400, 404, 405, 500):
            return {"ip": ip, "port": port, "url": f"http://{ip}:{port}", "label": f"RPI :{port}"}
    except Exception:
        pass
    return None


def scan_network_for_ps4s(ports: tuple = RPI_PORTS) -> list:
    """Scan all local /24 subnets across RPI ports (12801, 12800) in parallel.

    Returns a sorted list of dicts: [{'ip': ..., 'port': ..., 'url': ..., 'label': ...}].
    """
    local_ips = get_local_ipv4_addresses()
    local_ip_set = set(local_ips)

    subnets = []
    seen_subnets = set()
    for ip in local_ips:
        parts = ip.split(".")
        if len(parts) == 4:
            prefix = ".".join(parts[:3])
            if prefix not in seen_subnets:
                seen_subnets.add(prefix)
                subnets.append(prefix)

    tasks = []
    for prefix in subnets:
        for host in range(1, 255):
            candidate = f"{prefix}.{host}"
            if candidate in local_ip_set:
                continue
            for port in ports:
                tasks.append((candidate, port))

    found_by_ip = {}
    if tasks:
        with concurrent.futures.ThreadPoolExecutor(max_workers=64) as executor:
            future_map = {
                executor.submit(probe_ps4_endpoint, ip, port): (ip, port)
                for ip, port in tasks
            }
            for future in concurrent.futures.as_completed(future_map):
                try:
                    res = future.result()
                    if res:
                        ip = res["ip"]
                        # Prioriza a porta 12801 caso o mesmo PS4 responda em ambas
                        if ip not in found_by_ip or res["port"] == 12801:
                            found_by_ip[ip] = res
                except Exception:
                    pass

    results = list(found_by_ip.values())
    results.sort(key=lambda d: tuple(int(p) for p in d["ip"].split(".")))
    return results


def format_size(num_bytes: int) -> str:
    """Format byte size into human-readable units."""
    if num_bytes <= 0:
        return "0 B"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            return f"{size:.2f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024.0
    return f"{num_bytes} B"


def format_speed(bytes_per_sec: float) -> str:
    """Format transfer speed in MB/s or KB/s."""
    if bytes_per_sec <= 0:
        return "0.00 MB/s"
    mb_s = bytes_per_sec / (1024.0 * 1024.0)
    if mb_s >= 0.1:
        return f"{mb_s:.2f} MB/s"
    kb_s = bytes_per_sec / 1024.0
    return f"{kb_s:.1f} KB/s"


def parse_pkg_metadata(file_path: str) -> dict:
    """Extract PS4 PKG magic, internal param.sfo TITLE, CONTENT_ID, TITLE_ID, and package category."""
    info = {
        "valid_magic": False,
        "pkg_title": "",
        "app_ver": "",
        "content_id": "",
        "title_id": "",
        "pkg_type": "Jogo",
        "pkg_type_order": 0,
    }
    fname = os.path.basename(file_path)
    fname_lower = fname.lower()
    if any(k in fname_lower for k in ("update", "patch", "-a01", "-a02", "_v1.", "-v1.")):
        if "game" not in fname_lower:
            info["pkg_type"] = "Update"
            info["pkg_type_order"] = 1
    if any(k in fname_lower for k in ("dlc", "unlock", "addon", "unlocker")):
        info["pkg_type"] = "DLC"
        info["pkg_type_order"] = 2

    try:
        if not os.path.isfile(file_path) or os.path.getsize(file_path) < 128:
            return info
        with open(file_path, "rb") as f:
            chunk = f.read(2 * 1024 * 1024)

        if chunk[:4] == b"\x7fCNT":
            info["valid_magic"] = True

        match = re.search(rb"([A-Z0-9]{2}\d{4}-([A-Z]{4}\d{5})_\d{2}-[A-Z0-9_-]{16})", chunk[:1024])
        if match:
            info["content_id"] = match.group(1).decode("ascii", errors="ignore")
            info["title_id"] = match.group(2).decode("ascii", errors="ignore")
        else:
            m_name = re.search(r"\b(CUSA\d{5}|SCUS\d{5}|SLUS\d{5}|SCES\d{5}|SLES\d{5})\b", fname, re.I)
            if m_name:
                info["title_id"] = m_name.group(1).upper()

        # Extrai TITLE, TITLE_ID, CATEGORY e APP_VER direto do param.sfo embutido no PKG
        sfo_idx = chunk.find(b"\x00PSF\x01\x01\x00\x00")
        if sfo_idx >= 0 and sfo_idx + 20 <= len(chunk):
            sfo = chunk[sfo_idx : sfo_idx + 16384]
            k_off, d_off, count = struct.unpack_from("<III", sfo, 8)
            sfo_dict = {}
            for i in range(min(count, 120)):
                entry_pos = 20 + i * 16
                if entry_pos + 16 > len(sfo):
                    break
                ko, fmt, dlen, _dmax, do = struct.unpack_from("<HHIII", sfo, entry_pos)
                if k_off + ko >= len(sfo) or d_off + do + dlen > len(sfo):
                    continue
                k_end = sfo.find(b"\x00", k_off + ko)
                if k_end < 0:
                    continue
                key = sfo[k_off + ko : k_end].decode("utf-8", errors="ignore")
                if fmt in (0x0204, 0x0004):
                    val = sfo[d_off + do : d_off + do + dlen].rstrip(b"\x00").decode("utf-8", errors="ignore").strip()
                    sfo_dict[key] = val

            sfo_title = sfo_dict.get("TITLE", "").strip()
            sfo_tid = sfo_dict.get("TITLE_ID", "").strip()
            sfo_cid = sfo_dict.get("CONTENT_ID", "").strip()
            sfo_cat = sfo_dict.get("CATEGORY", "").strip().lower()
            sfo_ver = sfo_dict.get("APP_VER", "").strip() or sfo_dict.get("VERSION", "").strip()

            if sfo_tid:
                info["title_id"] = sfo_tid
            if sfo_cid:
                info["content_id"] = sfo_cid
            if sfo_ver:
                info["app_ver"] = sfo_ver

            if sfo_cat in ("gp", "gpc"):
                info["pkg_type"] = "Update"
                info["pkg_type_order"] = 1
            elif sfo_cat == "ac":
                info["pkg_type"] = "DLC"
                info["pkg_type_order"] = 2
            elif sfo_cat.startswith("gd"):
                info["pkg_type"] = "Jogo"
                info["pkg_type_order"] = 0

            if sfo_title:
                if info["pkg_type"] == "Update" and sfo_ver and sfo_ver.lower() not in sfo_title.lower():
                    info["pkg_title"] = f"{sfo_title} (Update v{sfo_ver})"
                else:
                    info["pkg_title"] = sfo_title
    except (OSError, struct.error):
        pass
    return info


SPLIT_PART_RE = re.compile(r"^(.*?)(?:_part|_|\.)(\d{1,3})\.pkg$", re.IGNORECASE)


class PkgHttpServer(socketserver.ThreadingTCPServer):
    """Multi-threaded HTTP server with strict exclusive bind on Windows."""

    allow_reuse_address = False
    daemon_threads = True

    def __init__(self, server_address, handler_cls, alias_map, name_map, stream_stats):
        self.alias_map = alias_map
        self.name_map = name_map
        self.stream_stats = stream_stats
        super().__init__(server_address, handler_cls)


class RangePkgHandler(http.server.BaseHTTPRequestHandler):
    """Serve mapped PKG files with HTTP/1.1 Keep-Alive, Range support, kernel sendfile(), and TCP_NODELAY."""

    protocol_version = "HTTP/1.1"

    def setup(self):
        super().setup()
        try:
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, SOCKET_SNDBUF_SIZE)
        except OSError:
            pass

    def log_message(self, format, *args):
        pass

    def _resolve_target(self):
        raw_path = self.path.split("?", 1)[0]
        with STATE_LOCK:
            entry = self.server.alias_map.get(raw_path)
            if entry:
                return entry
            decoded_name = urllib.parse.unquote(raw_path).lstrip("/")
            return self.server.name_map.get(decoded_name)

    def _parse_range(self, range_header: str, file_size: int):
        if not range_header:
            return None
        match = re.match(r"bytes=(\d*)-(\d*)", range_header.strip(), re.IGNORECASE)
        if not match:
            return None
        start_str, end_str = match.groups()
        if start_str == "" and end_str == "":
            return None
        if start_str == "":
            suffix_len = int(end_str)
            start = max(0, file_size - suffix_len)
            end = file_size - 1
        else:
            start = int(start_str)
            end = int(end_str) if end_str != "" else file_size - 1
            end = min(end, file_size - 1)
        if start < 0 or start > end or start >= file_size:
            return "invalid"
        return (start, end)

    def _send_headers(self, send_body: bool):
        entry = self._resolve_target()
        if not entry:
            self.send_error(404, "PKG not found")
            return

        file_path = entry["path"]
        if not os.path.isfile(file_path):
            self.send_error(404, "PKG missing on disk")
            return

        file_size = os.path.getsize(file_path)
        range_spec = self._parse_range(self.headers.get("Range"), file_size)

        conn_hdr = (self.headers.get("Connection") or "").lower()
        want_keepalive = (
            self.request_version == "HTTP/1.1" and "close" not in conn_hdr
        ) or ("keep-alive" in conn_hdr)
        self.close_connection = not want_keepalive

        if range_spec == "invalid":
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{file_size}")
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "keep-alive" if want_keepalive else "close")
            self.end_headers()
            return

        if range_spec is None:
            start = 0
            length = file_size
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(length))
            self.send_header("Connection", "keep-alive" if want_keepalive else "close")
            self.end_headers()
        else:
            start, end = range_spec
            length = end - start + 1
            self.send_response(206)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
            self.send_header("Content-Length", str(length))
            self.send_header("Connection", "keep-alive" if want_keepalive else "close")
            self.end_headers()

        if not send_body or length == 0:
            return

        stat_key = entry["stat_key"]
        try:
            self.wfile.flush()
            if length <= CHUNK_SIZE:
                with open(file_path, "rb", buffering=0) as pkg_file:
                    pkg_file.seek(start)
                    buf = bytearray(length)
                    mv = memoryview(buf)
                    offset = 0
                    while offset < length:
                        n_read = pkg_file.readinto(mv[offset:])
                        if not n_read:
                            break
                        offset += n_read
                    if offset > 0:
                        self.connection.sendall(mv[:offset])
                        with STATE_LOCK:
                            self.server.stream_stats[stat_key] = (
                                self.server.stream_stats.get(stat_key, 0) + offset
                            )
            else:
                self._stream_with_readahead(file_path, start, length, stat_key)
        except (ConnectionResetError, BrokenPipeError, OSError):
            self.close_connection = True

    def _stream_with_readahead(self, file_path: str, start: int, length: int, stat_key: str):
        """Stream large ranges using a 32 MB RAM read-ahead producer thread and direct sendall()."""
        chunk_q = queue.Queue(maxsize=READAHEAD_CHUNKS)
        stop_ev = threading.Event()
        read_err = []

        def _reader():
            try:
                with open(file_path, "rb", buffering=0) as pkg_file:
                    pkg_file.seek(start)
                    rem = length
                    while rem > 0 and not stop_ev.is_set():
                        want = min(CHUNK_SIZE, rem)
                        buf = bytearray(want)
                        mv = memoryview(buf)
                        got = 0
                        while got < want:
                            n = pkg_file.readinto(mv[got:])
                            if not n:
                                break
                            got += n
                        if got == 0:
                            break
                        chunk = bytes(mv[:got]) if got < want else buf
                        while not stop_ev.is_set():
                            try:
                                chunk_q.put(chunk, timeout=0.25)
                                break
                            except queue.Full:
                                continue
                        rem -= got
            except Exception as exc:
                read_err.append(exc)
            finally:
                while not stop_ev.is_set():
                    try:
                        chunk_q.put(None, timeout=0.25)
                        break
                    except queue.Full:
                        continue

        t = threading.Thread(target=_reader, daemon=True)
        t.start()
        try:
            while True:
                item = chunk_q.get()
                if item is None:
                    break
                self.connection.sendall(item)
                sent_len = len(item)
                with STATE_LOCK:
                    self.server.stream_stats[stat_key] = (
                        self.server.stream_stats.get(stat_key, 0) + sent_len
                    )
            if read_err:
                raise read_err[0]
        finally:
            stop_ev.set()
            t.join(timeout=1.0)

    def do_HEAD(self):
        self._send_headers(send_body=False)

    def do_GET(self):
        self._send_headers(send_body=True)


def start_http_server(alias_map: dict, name_map: dict, stream_stats: dict):
    """Start background HTTP server on DEFAULT_HTTP_PORT, FALLBACK_HTTP_PORT, or a free port."""
    for port in (DEFAULT_HTTP_PORT, FALLBACK_HTTP_PORT, 0):
        try:
            httpd = PkgHttpServer(("", port), RangePkgHandler, alias_map, name_map, stream_stats)
            actual_port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            return httpd, actual_port
        except OSError:
            continue
    raise RuntimeError("Nao foi possivel iniciar o servidor HTTP local.")


def post_json_ps4(ps4_base_url: str, endpoint: str, payload: dict, timeout: int = 12) -> dict:
    """Send an HTTP POST JSON request to the given PS4 Remote PKG Installer URL."""
    url = f"{ps4_base_url.rstrip('/')}{endpoint}"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as http_err:
        try:
            raw = http_err.read().decode("utf-8", errors="replace")
            if raw.strip().startswith("{"):
                data = json.loads(raw)
                if isinstance(data, dict):
                    data.setdefault("http_status", http_err.code)
                    return data
        except Exception:
            pass
        raise


def discover_pkgs(base_dir: str) -> list:
    """Backward-compatible helper returning all .pkg files in base_dir sorted smallest to largest."""
    if not os.path.isdir(base_dir):
        return []
    pkgs = []
    for entry in os.listdir(base_dir):
        full_path = os.path.join(base_dir, entry)
        if os.path.isfile(full_path) and entry.lower().endswith(".pkg"):
            pkgs.append((os.path.getsize(full_path), entry, full_path))
    pkgs.sort(key=lambda x: (x[0], x[1].lower()))

    items = []
    for idx, (size, name, path) in enumerate(pkgs):
        meta = parse_pkg_metadata(path)
        items.append(
            {
                "index": idx,
                "name": name,
                "display_name": name,
                "path": path,
                "parts": [path],
                "size": size,
                "alias": f"/pkg_{idx}.pkg",
                "stat_key": path,
                "title_id": meta["title_id"],
                "content_id": meta["content_id"],
                "pkg_type": meta["pkg_type"],
                "pkg_type_order": meta["pkg_type_order"],
                "valid_magic": meta["valid_magic"],
                "progress": 0,
                "speed_text": "0.00 MB/s",
                "status": "pendente",
                "error_code": "",
                "error_msg": "",
            }
        )
    return items


def get_appdata_config_path(app_folder_name: str = "PS4PKGStreamer") -> str:
    """Return persistent JSON config path inside Windows %APPDATA% (or ~/.config fallback)."""
    appdata = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    cfg_dir = os.path.join(appdata, app_folder_name)
    try:
        os.makedirs(cfg_dir, exist_ok=True)
    except OSError:
        pass
    return os.path.join(cfg_dir, LIBRARY_FILENAME)


class SoundManager:
    """Synthesize soft Apple-like WAV UI sound effects in memory and play via winsound."""

    SAMPLE_RATE = 44100

    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._sounds = {}
        self._queue = queue.Queue(maxsize=6)
        self._build_all_sounds()
        if winsound is not None:
            threading.Thread(target=self._worker_loop, daemon=True).start()

    def _worker_loop(self):
        while True:
            wav_bytes = self._queue.get()
            if wav_bytes is None:
                return
            try:
                winsound.PlaySound(
                    wav_bytes,
                    winsound.SND_MEMORY | winsound.SND_NODEFAULT,
                )
            except Exception:
                pass

    @classmethod
    def _render_notes(cls, notes: list, volume: float = 0.40) -> bytes:
        """Render a sequence of (freq_hz, duration_sec) into an in-memory 16-bit mono WAV."""
        frames = bytearray()
        sr = cls.SAMPLE_RATE
        for freq, dur in notes:
            n_samples = max(1, int(sr * dur))
            fade_len = max(1, int(n_samples * 0.22))
            for i in range(n_samples):
                env = 1.0
                if i < fade_len:
                    env = i / fade_len
                elif i > n_samples - fade_len:
                    env = (n_samples - i) / fade_len
                val = math.sin(2.0 * math.pi * freq * (i / sr))
                sample = int(32767 * volume * env * val)
                frames.extend(struct.pack("<h", max(-32767, min(32767, sample))))
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(bytes(frames))
        return buf.getvalue()

    def _build_all_sounds(self):
        self._sounds = {
            "click": self._render_notes([(760, 0.025)], volume=0.32),
            "queue_add": self._render_notes([(523.25, 0.045), (659.25, 0.060)], volume=0.38),
            "remove": self._render_notes([(440.0, 0.040), (311.13, 0.055)], volume=0.35),
            "send_start": self._render_notes(
                [(523.25, 0.045), (659.25, 0.045), (783.99, 0.080)], volume=0.40
            ),
            "pkg_done": self._render_notes([(659.25, 0.070), (987.77, 0.135)], volume=0.42),
            "queue_complete": self._render_notes(
                [(523.25, 0.075), (659.25, 0.075), (783.99, 0.085), (1046.50, 0.20)],
                volume=0.45,
            ),
            "error": self._render_notes([(329.63, 0.095), (246.94, 0.145)], volume=0.40),
        }

    def play(self, name: str):
        if not self.enabled or winsound is None:
            return
        wav_bytes = self._sounds.get(name)
        if not wav_bytes:
            return
        try:
            if self._queue.full():
                try:
                    self._queue.get_nowait()
                except queue.Empty:
                    pass
            self._queue.put_nowait(wav_bytes)
        except Exception:
            pass


class LibraryStore:
    """Manage persistent available games library saved in %APPDATA%\\PS4PKGStreamer\\biblioteca_ps4.json."""

    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        self.json_path = get_appdata_config_path()
        self.watched_folders = [base_dir]
        self.records = {}  # key: normalized primary file path -> dict
        self.language = "pt"
        self.language_configured = False
        self.onboarding_seen = False
        self.sound_enabled = True
        self.sound_enabled = True
        self.load()

    @staticmethod
    def _norm(path: str) -> str:
        return os.path.normcase(os.path.abspath(path))

    def load(self):
        if os.path.isfile(self.json_path):
            try:
                with open(self.json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if data.get("language") in TRANSLATIONS:
                    self.language = data["language"]
                self.language_configured = bool(data.get("language_configured", False))
                self.onboarding_seen = bool(data.get("onboarding_seen", False))
                self.sound_enabled = bool(data.get("sound_enabled", True))
                folders = data.get("watched_folders") or [self.base_dir]
                self.watched_folders = []
                for fld in folders:
                    if os.path.isdir(fld) and fld not in self.watched_folders:
                        self.watched_folders.append(fld)
                if not self.watched_folders:
                    self.watched_folders = [self.base_dir]

                for rec in data.get("records", []):
                    p = rec.get("path")
                    if p:
                        self.records[self._norm(p)] = rec
            except Exception:
                self.watched_folders = [self.base_dir]
                self.records = {}
        self.refresh_from_disk()

    def save(self):
        payload = {
            "language": self.language,
            "language_configured": self.language_configured,
            "onboarding_seen": self.onboarding_seen,
            "sound_enabled": self.sound_enabled,
            "watched_folders": self.watched_folders,
            "records": list(self.records.values()),
        }
        try:
            os.makedirs(os.path.dirname(self.json_path), exist_ok=True)
            with open(self.json_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
        except OSError:
            pass

    def set_language(self, lang_code: str):
        if lang_code in TRANSLATIONS:
            self.language = lang_code
            self.language_configured = True
            self.save()

    def mark_onboarding_seen(self):
        self.onboarding_seen = True
        self.save()

    def set_sound_enabled(self, enabled: bool):
        self.sound_enabled = bool(enabled)
        self.save()

    def factory_reset(self):
        """Delete all persisted AppData config/library files and reset in-memory state."""
        cfg_dir = os.path.dirname(self.json_path)
        if os.path.isdir(cfg_dir):
            shutil.rmtree(cfg_dir, ignore_errors=True)
        elif os.path.isfile(self.json_path):
            try:
                os.remove(self.json_path)
            except OSError:
                pass
        self.watched_folders = [self.base_dir]
        self.records = {}
        self.language = "pt"
        self.language_configured = False
        self.onboarding_seen = False
        self.sound_enabled = True

    def add_pkg_file(self, file_path: str) -> dict | None:
        if not file_path or not file_path.lower().endswith(".pkg"):
            return None
        abs_path = os.path.abspath(file_path)
        key = self._norm(abs_path)
        rec = self.records.get(key, {})
        rec["path"] = abs_path
        rec["removed"] = False
        if not rec.get("display_name"):
            rec["display_name"] = os.path.basename(abs_path)
        self._enrich_record(rec)
        self.records[key] = rec
        self.save()
        return rec

    def add_folder(self, folder_path: str) -> int:
        if not folder_path or not os.path.isdir(folder_path):
            return 0
        abs_folder = os.path.abspath(folder_path)
        if abs_folder not in self.watched_folders:
            self.watched_folders.append(abs_folder)
        before = len(self.get_visible_records())
        # Reativa registros dessa pasta que tinham sido ocultados
        for rec in self.records.values():
            if os.path.dirname(self._norm(rec["path"])) == self._norm(abs_folder):
                rec["removed"] = False
        self.refresh_from_disk()
        after = len(self.get_visible_records())
        return max(0, after - before)

    def remove_record(self, path: str):
        key = self._norm(path)
        if key in self.records:
            self.records[key]["removed"] = True
            self.save()

    def rename_record(self, path: str, new_display_name: str, rename_on_disk: bool = False) -> tuple[bool, str, str]:
        """Update display name and optionally rename the .pkg file on disk."""
        key = self._norm(path)
        rec = self.records.get(key)
        if not rec:
            return False, "Item nao encontrado na biblioteca.", path

        clean_name = new_display_name.strip()
        if not clean_name:
            return False, "O nome nao pode ser vazio.", path

        old_path = rec["path"]
        new_path = old_path

        if rename_on_disk and os.path.isfile(old_path) and len(rec.get("parts", [old_path])) == 1:
            disk_name = clean_name if clean_name.lower().endswith(".pkg") else f"{clean_name}.pkg"
            invalid_chars = set('<>:"/\\|?*')
            if any(c in invalid_chars for c in disk_name):
                return False, "O nome de arquivo contem caracteres invalidos para o Windows.", old_path
            candidate_path = os.path.join(os.path.dirname(old_path), disk_name)
            if self._norm(candidate_path) != key:
                if os.path.exists(candidate_path):
                    return False, f"Ja existe um arquivo chamado '{disk_name}' na pasta.", old_path
                try:
                    os.rename(old_path, candidate_path)
                    new_path = candidate_path
                except OSError as exc:
                    return False, f"Nao foi possivel renomear no disco: {exc}", old_path

        if new_path != old_path:
            del self.records[key]
            new_key = self._norm(new_path)
            rec["path"] = new_path
            rec["parts"] = [new_path]
            rec["display_name"] = clean_name
            rec["custom_named"] = True
            self._enrich_record(rec)
            self.records[new_key] = rec
        else:
            rec["display_name"] = clean_name
            rec["custom_named"] = True

        self.save()
        return True, "Nome atualizado com sucesso.", new_path

    def _enrich_record(self, rec: dict):
        primary_path = rec["path"]
        parts = rec.get("parts") or [primary_path]
        exists = all(os.path.isfile(p) for p in parts)
        rec["exists"] = exists
        if exists:
            total_size = sum(os.path.getsize(p) for p in parts)
            rec["size"] = total_size
            meta = parse_pkg_metadata(primary_path)
            rec["pkg_title"] = meta["pkg_title"]
            rec["title_id"] = meta["title_id"]
            rec["content_id"] = meta["content_id"]
            rec["pkg_type"] = meta["pkg_type"]
            rec["pkg_type_order"] = meta["pkg_type_order"]
            rec["valid_magic"] = meta["valid_magic"]
            # Usa automaticamente o titulo real embutido no PKG caso o usuario nao tenha renomeado manualmente
            if meta["pkg_title"] and not rec.get("custom_named"):
                rec["display_name"] = meta["pkg_title"]
            elif not rec.get("display_name"):
                rec["display_name"] = os.path.basename(primary_path)
            if total_size == 0:
                rec["disk_status"] = "0 Bytes"
            elif not meta["valid_magic"]:
                rec["disk_status"] = "PKG Inválido"
            else:
                rec["disk_status"] = f"OK ({len(parts)} partes)" if len(parts) > 1 else "OK"
        else:
            rec["size"] = rec.get("size", 0)
            rec["disk_status"] = "Ausente no HD"

    def refresh_from_disk(self, restore_removed: bool = False):
        # Garante que a pasta atual onde o programa está seja sempre monitorada no Refresh
        if os.path.isdir(self.base_dir) and all(
            self._norm(f) != self._norm(self.base_dir) for f in self.watched_folders
        ):
            self.watched_folders.insert(0, self.base_dir)
        # Descobre arquivos nas pastas monitoradas agrupando pacotes divididos (_0.pkg, _1.pkg...)
        for folder in list(self.watched_folders):
            if not os.path.isdir(folder):
                continue
            try:
                entries = sorted(os.listdir(folder))
            except OSError:
                continue

            split_groups = {}
            single_files = []
            for entry in entries:
                full_path = os.path.join(folder, entry)
                if not os.path.isfile(full_path) or not entry.lower().endswith(".pkg"):
                    continue
                m = SPLIT_PART_RE.match(entry)
                if m:
                    base_prefix = m.group(1)
                    part_num = int(m.group(2))
                    grp_key = os.path.join(folder, base_prefix).lower()
                    split_groups.setdefault(grp_key, []).append((part_num, full_path, entry))
                else:
                    single_files.append(full_path)

            for grp_key, part_list in split_groups.items():
                part_list.sort(key=lambda x: x[0])
                if len(part_list) > 1 and part_list[0][0] in (0, 1):
                    primary_path = part_list[0][1]
                    all_parts = [p[1] for p in part_list]
                    key = self._norm(primary_path)
                    rec = self.records.get(key, {})
                    rec["path"] = primary_path
                    rec["parts"] = all_parts
                    if not rec.get("display_name"):
                        rec["display_name"] = os.path.basename(primary_path)
                    if restore_removed:
                        rec["removed"] = False
                    else:
                        rec.setdefault("removed", False)
                    self.records[key] = rec
                    for extra_part in all_parts[1:]:
                        extra_key = self._norm(extra_part)
                        if extra_key in self.records:
                            del self.records[extra_key]
                else:
                    for _, fp, _ in part_list:
                        single_files.append(fp)

            for fp in single_files:
                key = self._norm(fp)
                rec = self.records.get(key, {})
                rec["path"] = fp
                rec["parts"] = [fp]
                if not rec.get("display_name"):
                    rec["display_name"] = os.path.basename(fp)
                if restore_removed:
                    rec["removed"] = False
                else:
                    rec.setdefault("removed", False)
                self.records[key] = rec

        for rec in self.records.values():
            self._enrich_record(rec)
        self.save()

    def get_visible_records(self, search_query: str = "") -> list:
        q = search_query.strip().lower()
        out = []
        for rec in self.records.values():
            if rec.get("removed"):
                continue
            if q:
                hay = f"{rec.get('display_name', '')} {rec.get('title_id', '')} {rec.get('path', '')}".lower()
                if q not in hay:
                    continue
            out.append(rec)
        out.sort(key=lambda r: (r.get("size", 0), r.get("display_name", "").lower()))
        return out


class Ps4PkgSenderGUI:
    """Modern dark-themed Tkinter GUI for PS4 Remote PKG Installer batch management."""

    BG_MAIN = "#0d1117"
    BG_CARD = "#161b22"
    BG_ROW_A = "#161b22"
    BG_ROW_B = "#1c2128"
    BG_ROW_SEL = "#1f3a5f"
    BG_MAIN = "#0d1117"
    BG_CARD = "#161b22"
    BG_ROW_A = "#161b22"
    BG_ROW_B = "#1b2028"
    BG_ROW_SEL = "#1d3557"
    BG_HEADER = "#21262d"
    BDR = "#30363d"
    TXT = "#e6edf3"
    TXT_DIM = "#8b949e"
    BLU = "#388bfd"
    BLU_BTN = "#1f6feb"
    GRN = "#238636"
    GRN_HOV = "#2ea043"
    RED = "#da3633"
    RED_HOV = "#b62324"
    ORG = "#d29922"

    def __init__(self, root: ctk.CTk, base_dir: str):
        self.root = root
        self.base_dir = base_dir
        self.root.title("PS4 PKG Streamer")
        self.root.geometry("1240x800")
        self.root.minsize(1060, 680)
        self.root.configure(fg_color=self.BG_MAIN)

        self.store = LibraryStore(base_dir)
        self.sound = SoundManager(enabled=self.store.sound_enabled)
        self.discovered_ps4s = []  # [{'ip', 'port', 'url', 'label'}]
        self.active_ps4 = None  # dict or None

        self.alias_map = {}
        self.name_map = {}
        self.stream_stats = {}
        self.httpd, self.http_port = start_http_server(
            self.alias_map, self.name_map, self.stream_stats
        )

        self.queue_items = []  # list of dicts
        self.selected_queue_paths = set()
        self.selected_lib_paths = set()
        self.last_focused_panel = "lib"
        self.drag_source_index = None

        self.is_sending = False
        self.pause_requested = False
        self.stop_requested = False
        self.worker_thread = None

        self.sort_state = {"col": "size", "asc": True}
        self.lib_sort_state = {"col": "size", "asc": True}
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.render_library_rows())

        self.container = ctk.CTkFrame(self.root, fg_color=self.BG_MAIN, corner_radius=0)
        self.container.pack(fill="both", expand=True)

        self.splash_frame = None
        self.main_frame = None
        self.spinner_angle = 0
        self.spinner_running = False

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self._bind_shortcuts()
        self.root.title(self.tr("app_title"))
        if not self.store.language_configured:
            self.show_first_run_language_screen()
        elif not self.store.onboarding_seen:
            self.show_first_run_rpi_notice_screen()
        else:
            self.show_splash_and_scan()

    def tr(self, key: str, **kwargs) -> str:
        """Translate UI key into the currently selected language."""
        lang_dict = TRANSLATIONS.get(self.store.language, TRANSLATIONS["pt"])
        text = lang_dict.get(key) or TRANSLATIONS["pt"].get(key, key)
        if kwargs:
            try:
                return text.format(**kwargs)
            except Exception:
                return text
        return text

    # ------------------------------------------------------------------
    # First-Run Language Selection Screen (Exibida apenas na 1ª vez!)
    # ------------------------------------------------------------------
    def show_first_run_language_screen(self):
        if self.main_frame:
            self.main_frame.destroy()
            self.main_frame = None
        if self.splash_frame:
            self.splash_frame.destroy()

        self.splash_frame = ctk.CTkFrame(self.container, fg_color=self.BG_MAIN, corner_radius=0)
        self.splash_frame.pack(fill="both", expand=True)

        card = ctk.CTkFrame(
            self.splash_frame,
            fg_color=self.BG_CARD,
            border_color=self.BDR,
            border_width=1,
            corner_radius=16,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")
        self.splash_card = card

        ctk.Label = ctk.CTkLabel  # readability alias not needed; using ctk.CTkLabel directly
        ctk.CTkLabel(
            card,
            text="🌐  Select Your Language / Selecione seu Idioma",
            font=("Segoe UI", 20, "bold"),
            text_color="#58a6ff",
        ).pack(padx=36, pady=(28, 6))

        ctk.CTkLabel(
            card,
            text=(
                "Esta escolha aparece apenas na primeira vez que você abre o programa.\n"
                "Depois, você pode alterar o idioma a qualquer momento em ⚙ Configs."
            ),
            font=("Segoe UI", 12),
            text_color=self.TXT_DIM,
            justify="center",
        ).pack(padx=36, pady=(0, 20))

        grid_frame = ctk.CTkFrame(card, fg_color="transparent")
        grid_frame.pack(padx=32, pady=(0, 28))

        def pick_lang(code: str):
            self.sound.play("click")
            self.store.set_language(code)
            self.root.title(self.tr("app_title"))
            if not self.store.onboarding_seen:
                self.show_first_run_rpi_notice_screen()
            else:
                self.show_splash_and_scan()

        for idx, (code, label) in enumerate(LANGUAGES):
            r = idx // 3
            c = idx % 3
            btn_frame = ctk.CTkFrame(
                grid_frame,
                fg_color=self.BLU_BTN,
                border_color="#58a6ff",
                border_width=1,
                corner_radius=10,
                width=255,
                height=44,
                cursor="hand2",
            )
            btn_frame.pack_propagate(False)
            btn_frame.grid(row=r, column=c, padx=7, pady=7)

            flag_cv = tk.Canvas(
                btn_frame,
                width=28,
                height=18,
                bg=self.BLU_BTN,
                highlightthickness=1,
                highlightbackground="#0d1117",
                cursor="hand2",
            )
            flag_cv.pack(side="left", padx=(14, 10), pady=12)
            self._draw_flag_icon(flag_cv, code)

            lbl = ctk.CTkLabel(
                btn_frame,
                text=label,
                font=("Segoe UI", 12, "bold"),
                text_color="#ffffff",
                fg_color="transparent",
                anchor="w",
                cursor="hand2",
            )
            lbl.pack(side="left", fill="both", expand=True, padx=(0, 12))

            def on_enter(_e, f=btn_frame, fc=flag_cv):
                f.configure(fg_color=self.BLU)
                fc.configure(bg=self.BLU)

            def on_leave(_e, f=btn_frame, fc=flag_cv):
                f.configure(fg_color=self.BLU_BTN)
                fc.configure(bg=self.BLU_BTN)

            for w in (btn_frame, flag_cv, lbl):
                w.bind("<Button-1>", lambda _e, cd=code: pick_lang(cd))
                w.bind("<Enter>", on_enter)
                w.bind("<Leave>", on_leave)

    @staticmethod
    def _draw_flag_icon(cv: tk.Canvas, code: str):
        """Draw a crisp 28x18 vector flag for each supported language."""
        w, h = 28, 18
        if code == "pt":
            cv.create_rectangle(0, 0, w, h, fill="#009c3b", outline="")
            cv.create_polygon(14, 2, 26, 9, 14, 16, 2, 9, fill="#ffdf00", outline="")
            cv.create_oval(10, 5, 18, 13, fill="#002776", outline="")
        elif code == "en":
            for i in range(7):
                col = "#b22234" if i % 2 == 0 else "#ffffff"
                cv.create_rectangle(0, i * h / 7, w, (i + 1) * h / 7, fill=col, outline="")
            cv.create_rectangle(0, 0, 13, 10, fill="#3c3b6e", outline="")
            for sx in (3, 7, 10):
                for sy in (2, 5, 8):
                    cv.create_rectangle(sx, sy, sx + 1, sy + 1, fill="#ffffff", outline="")
        elif code == "es":
            cv.create_rectangle(0, 0, w, 5, fill="#aa151b", outline="")
            cv.create_rectangle(0, 5, w, 13, fill="#f1bf00", outline="")
            cv.create_rectangle(0, 13, w, h, fill="#aa151b", outline="")
            cv.create_rectangle(6, 7, 9, 11, fill="#aa151b", outline="")
        elif code == "fr":
            cv.create_rectangle(0, 0, 9, h, fill="#0055a4", outline="")
            cv.create_rectangle(9, 0, 19, h, fill="#ffffff", outline="")
            cv.create_rectangle(19, 0, w, h, fill="#ef4135", outline="")
        elif code == "de":
            cv.create_rectangle(0, 0, w, 6, fill="#111111", outline="")
            cv.create_rectangle(0, 6, w, 12, fill="#dd0000", outline="")
            cv.create_rectangle(0, 12, w, h, fill="#ffce00", outline="")
        elif code == "it":
            cv.create_rectangle(0, 0, 9, h, fill="#009246", outline="")
            cv.create_rectangle(9, 0, 19, h, fill="#ffffff", outline="")
            cv.create_rectangle(19, 0, w, h, fill="#ce2b37", outline="")
        elif code == "ru":
            cv.create_rectangle(0, 0, w, 6, fill="#ffffff", outline="")
            cv.create_rectangle(0, 6, w, 12, fill="#0039a6", outline="")
            cv.create_rectangle(0, 12, w, h, fill="#d52b1e", outline="")
        elif code == "ar":
            cv.create_rectangle(0, 0, w, h, fill="#006c35", outline="")
            cv.create_line(7, 7, 21, 7, fill="#ffffff", width=2)
            cv.create_line(6, 12, 22, 12, fill="#ffffff", width=2)
        elif code == "hi":
            cv.create_rectangle(0, 0, w, 6, fill="#ff9933", outline="")
            cv.create_rectangle(0, 6, w, 12, fill="#ffffff", outline="")
            cv.create_rectangle(0, 12, w, h, fill="#138808", outline="")
            cv.create_oval(11, 6, 17, 12, outline="#000080", width=1)
        elif code == "zh":
            cv.create_rectangle(0, 0, w, h, fill="#de2910", outline="")
            cv.create_oval(3, 3, 8, 8, fill="#ffde00", outline="")
            for sx, sy in ((10, 2), (12, 5), (12, 8), (10, 10)):
                cv.create_oval(sx, sy, sx + 2, sy + 2, fill="#ffde00", outline="")
        elif code == "ja":
            cv.create_rectangle(0, 0, w, h, fill="#ffffff", outline="")
            cv.create_oval(9, 4, 19, 14, fill="#bc002d", outline="")
        elif code == "ko":
            cv.create_rectangle(0, 0, w, h, fill="#ffffff", outline="")
            cv.create_oval(9, 4, 19, 14, fill="#cd2e3a", outline="")
            cv.create_arc(9, 4, 19, 14, start=180, extent=180, fill="#0047a0", outline="")
            cv.create_line(4, 3, 7, 6, fill="#111111", width=1)
            cv.create_line(21, 6, 24, 3, fill="#111111", width=1)
            cv.create_line(4, 15, 7, 12, fill="#111111", width=1)
            cv.create_line(21, 12, 24, 15, fill="#111111", width=1)

    # ------------------------------------------------------------------
    # First-Run RPI Requirement Notice Screen (Exibida apenas na 1ª vez!)
    # ------------------------------------------------------------------
    def show_first_run_rpi_notice_screen(self):
        if self.main_frame:
            self.main_frame.destroy()
            self.main_frame = None
        if self.splash_frame:
            self.splash_frame.destroy()

        self.splash_frame = ctk.CTkFrame(self.container, fg_color=self.BG_MAIN, corner_radius=0)
        self.splash_frame.pack(fill="both", expand=True)

        card = ctk.CTkFrame(
            self.splash_frame,
            fg_color=self.BG_CARD,
            border_color=self.ORG,
            border_width=2,
            corner_radius=16,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            card,
            text=self.tr("onboarding_title"),
            font=("Segoe UI", 20, "bold"),
            text_color=self.ORG,
            justify="center",
        ).pack(padx=44, pady=(34, 14))

        ctk.CTkLabel(
            card,
            text=self.tr("onboarding_msg"),
            font=("Segoe UI", 14),
            text_color=self.TXT,
            justify="center",
            wraplength=540,
        ).pack(padx=44, pady=(0, 28))

        def proceed_after_onboarding():
            self.sound.play("click")
            self.store.mark_onboarding_seen()
            self.show_splash_and_scan()

        ctk.CTkButton(
            card,
            text=self.tr("onboarding_btn"),
            font=("Segoe UI", 14, "bold"),
            fg_color=self.GRN,
            hover_color=self.GRN_HOV,
            text_color="#ffffff",
            corner_radius=10,
            height=44,
            cursor="hand2",
            command=proceed_after_onboarding,
        ).pack(padx=44, pady=(0, 34))

    # ------------------------------------------------------------------
    # Settings Modal (Para alterar o idioma e restaurar fábrica)
    # ------------------------------------------------------------------
    def show_settings_modal(self):
        self.sound.play("click")
        dlg = ctk.CTkToplevel(self.root)
        dlg.title(self.tr("settings_title"))
        dlg.configure(fg_color=self.BG_CARD)
        dlg.geometry("480x375")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()

        ctk.CTkLabel(
            dlg,
            text=f"⚙  {self.tr('settings_title')}",
            font=("Segoe UI", 17, "bold"),
            text_color="#58a6ff",
        ).pack(pady=(20, 14))

        body = ctk.CTkFrame(dlg, fg_color="transparent")
        body.pack(fill="x", padx=26)

        ctk.CTkLabel(
            body,
            text=self.tr("select_lang_lbl"),
            font=("Segoe UI", 12, "bold"),
            text_color=self.TXT,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        lang_labels = [lbl for _, lbl in LANGUAGES]
        lang_codes = [cd for cd, _ in LANGUAGES]
        cur_idx = lang_codes.index(self.store.language) if self.store.language in lang_codes else 0
        lang_menu = ctk.CTkOptionMenu(
            body,
            values=lang_labels,
            font=("Segoe UI", 13),
            fg_color=self.BG_HEADER,
            button_color=self.BLU_BTN,
            button_hover_color=self.BLU,
            dropdown_fg_color=self.BG_CARD,
            dropdown_hover_color=self.BLU_BTN,
            text_color=self.TXT,
            corner_radius=8,
            height=36,
        )
        lang_menu.set(lang_labels[cur_idx])
        lang_menu.pack(fill="x", pady=(0, 14))

        sound_var = ctk.BooleanVar(value=self.store.sound_enabled)
        ctk.CTkSwitch(
            body,
            text=self.tr("sound_effects_lbl"),
            variable=sound_var,
            font=("Segoe UI", 12, "bold"),
            text_color=self.TXT,
            progress_color=self.GRN,
            button_color="#ffffff",
            cursor="hand2",
        ).pack(anchor="w", pady=(0, 18))

        btns = ctk.CTkFrame(dlg, fg_color="transparent")
        btns.pack(fill="x", padx=26, pady=4)

        def save_and_apply():
            chosen_lbl = lang_menu.get()
            chosen_code = lang_codes[lang_labels.index(chosen_lbl)] if chosen_lbl in lang_labels else "pt"
            self.store.set_language(chosen_code)
            self.store.set_sound_enabled(sound_var.get())
            self.sound.enabled = self.store.sound_enabled
            self.sound.play("click")
            self.root.title(self.tr("app_title"))
            dlg.destroy()
            self.build_main_screen()

        ctk.CTkButton(
            btns,
            text=self.tr("save_btn"),
            font=("Segoe UI", 13, "bold"),
            fg_color=self.GRN,
            hover_color=self.GRN_HOV,
            text_color="#ffffff",
            corner_radius=8,
            height=36,
            cursor="hand2",
            command=save_and_apply,
        ).pack(side="left")

        ctk.CTkButton(
            btns,
            text=self.tr("cancel_btn"),
            font=("Segoe UI", 13),
            fg_color=self.BG_HEADER,
            hover_color=self.BDR,
            text_color=self.TXT,
            border_color=self.BDR,
            border_width=1,
            corner_radius=8,
            height=36,
            cursor="hand2",
            command=dlg.destroy,
        ).pack(side="right")

        ctk.CTkFrame(dlg, fg_color=self.BDR, height=1).pack(fill="x", padx=26, pady=(18, 14))

        def do_factory_reset():
            if not messagebox.askyesno(
                self.tr("factory_reset_confirm_title"),
                self.tr("factory_reset_confirm_msg"),
                icon="warning",
                parent=dlg,
            ):
                return
            self.stop_requested = True
            self.spinner_running = False
            self.store.factory_reset()
            try:
                dlg.destroy()
            except Exception:
                pass
            try:
                self.httpd.shutdown()
                self.httpd.server_close()
            except Exception:
                pass
            try:
                self.root.destroy()
            except Exception:
                pass
            args = [sys.executable] + (sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv)
            subprocess.Popen(args)
            sys.exit(0)

        ctk.CTkButton(
            dlg,
            text=self.tr("factory_reset_btn"),
            font=("Segoe UI", 13, "bold"),
            fg_color=self.RED,
            hover_color=self.RED_HOV,
            text_color="#ffffff",
            corner_radius=8,
            height=38,
            cursor="hand2",
            command=do_factory_reset,
        ).pack(fill="x", padx=26)

    # ------------------------------------------------------------------
    # Splash Screen: "Procurando PS4 na rede..."
    # ------------------------------------------------------------------
    def show_splash_and_scan(self):
        if self.main_frame:
            self.main_frame.destroy()
            self.main_frame = None
        if self.splash_frame:
            self.splash_frame.destroy()

        self.splash_frame = ctk.CTkFrame(self.container, fg_color=self.BG_MAIN, corner_radius=0)
        self.splash_frame.pack(fill="both", expand=True)

        card = ctk.CTkFrame(
            self.splash_frame,
            fg_color=self.BG_CARD,
            border_color=self.BDR,
            border_width=1,
            corner_radius=16,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")
        self.splash_card = card

        self.splash_icon_lbl = ctk.CTkLabel(
            card, text="📡", font=("Segoe UI", 36), text_color="#58a6ff"
        )
        self.splash_icon_lbl.pack(padx=40, pady=(28, 10))

        self.splash_title_lbl = ctk.CTkLabel(
            card,
            text=self.tr("searching_ps4"),
            font=("Segoe UI", 20, "bold"),
            text_color="#58a6ff",
        )
        self.splash_title_lbl.pack(padx=40, pady=(0, 6))

        local_ips = get_local_ipv4_addresses()
        ip_txt = ", ".join(local_ips) if local_ips else "127.0.0.1"
        self.splash_sub_lbl = ctk.CTkLabel(
            card,
            text=self.tr("scanning_sub", ips=ip_txt),
            font=("Segoe UI", 12),
            text_color=self.TXT_DIM,
            justify="center",
        )
        self.splash_sub_lbl.pack(padx=40, pady=(0, 16))

        self.splash_progress = ctk.CTkProgressBar(
            card,
            width=360,
            height=8,
            corner_radius=4,
            fg_color=self.BG_HEADER,
            progress_color=self.BLU_BTN,
            mode="indeterminate",
        )
        self.splash_progress.pack(padx=40, pady=(0, 18))
        self.splash_progress.start()

        self.splash_btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        self.splash_btn_frame.pack(padx=32, pady=(0, 28))

        threading.Thread(target=self._background_ps4_scan, daemon=True).start()

    def _background_ps4_scan(self):
        found = scan_network_for_ps4s(RPI_PORTS)
        self.root.after(0, lambda: self._on_scan_complete(found))

    def _on_scan_complete(self, found: list):
        self.spinner_running = False
        if hasattr(self, "splash_progress") and self.splash_progress.winfo_exists():
            self.splash_progress.stop()
            self.splash_progress.pack_forget()
        self.discovered_ps4s = found

        if len(found) == 1:
            self.active_ps4 = found[0]
            self._show_ps4_found_success(found[0])
            return

        if len(found) > 1:
            self._prompt_multiple_ps4_choice(found)
            return

        self.splash_icon_lbl.configure(text="⚠", text_color=self.ORG)
        self.splash_title_lbl.configure(text=self.tr("no_ps4_found"), text_color=self.ORG)
        self.sound.play("error")
        self.splash_sub_lbl.configure(text=self.tr("no_ps4_sub"))
        for child in self.splash_btn_frame.winfo_children():
            child.destroy()

        ctk.CTkButton(
            self.splash_btn_frame,
            text=self.tr("btn_retry_scan"),
            font=("Segoe UI", 13, "bold"),
            fg_color=self.BLU_BTN,
            hover_color=self.BLU,
            text_color="#ffffff",
            corner_radius=8,
            height=38,
            cursor="hand2",
            command=self.show_splash_and_scan,
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            self.splash_btn_frame,
            text=self.tr("btn_manual_ip"),
            font=("Segoe UI", 13, "bold"),
            fg_color=self.BG_HEADER,
            hover_color=self.BDR,
            text_color=self.TXT,
            border_color=self.BDR,
            border_width=1,
            corner_radius=8,
            height=38,
            cursor="hand2",
            command=self._prompt_manual_ip_from_splash,
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            self.splash_btn_frame,
            text=self.tr("btn_offline_lib"),
            font=("Segoe UI", 13),
            fg_color="transparent",
            hover_color=self.BG_HEADER,
            text_color=self.TXT_DIM,
            border_color=self.BDR,
            border_width=1,
            corner_radius=8,
            height=38,
            cursor="hand2",
            command=self._open_offline_mode,
        ).pack(side="left", padx=6)

    def _show_ps4_found_success(self, ps4: dict):
        """Show a 3-second success card and fade into the main screen."""
        self.sound.play("pkg_done")
        if hasattr(self, "splash_card") and self.splash_card.winfo_exists():
            self.splash_card.configure(border_color=self.GRN, border_width=2)
        self.splash_icon_lbl.configure(text="✓", text_color="#3fb950")
        self.splash_title_lbl.configure(text="PS4 Encontrado!", text_color="#3fb950")
        self.splash_sub_lbl.configure(
            text=f"Conectado a PS4 {ps4['ip']}:{ps4['port']} ({ps4['label']})\nAbrindo PS4 PKG Streamer..."
        )
        for child in self.splash_btn_frame.winfo_children():
            child.destroy()

        prog = ctk.CTkProgressBar(
            self.splash_btn_frame,
            width=320,
            height=8,
            corner_radius=4,
            fg_color=self.BG_HEADER,
            progress_color=self.GRN,
            mode="determinate",
        )
        prog.set(0.0)
        prog.pack(pady=(4, 0))

        steps = 30
        step_ms = 90  # 30 * 90ms = 2.7s + ~0.3s fade = ~3.0s

        def tick(step: int):
            if not self.splash_frame or not self.splash_frame.winfo_exists():
                return
            if step <= steps:
                prog.set(step / steps)
                self.root.after(step_ms, lambda: tick(step + 1))
            else:
                self._fade_to_main_screen()

        tick(0)

    def _fade_to_main_screen(self):
        """Smooth alpha fade transition from splash/selection screen to main screen."""
        alphas_out = [0.85, 0.70, 0.55, 0.40, 0.25, 0.15]
        alphas_in = [0.25, 0.45, 0.65, 0.85, 1.0]

        def set_alpha(val: float):
            try:
                self.root.attributes("-alpha", val)
            except Exception:
                pass

        def fade_in(idx: int):
            if idx < len(alphas_in):
                set_alpha(alphas_in[idx])
                self.root.after(25, lambda: fade_in(idx + 1))

        def fade_out(idx: int):
            if idx < len(alphas_out):
                set_alpha(alphas_out[idx])
                self.root.after(25, lambda: fade_out(idx + 1))
            else:
                self.build_main_screen()
                fade_in(0)

        fade_out(0)

    def _prompt_multiple_ps4_choice(self, found: list):
        self.sound.play("pkg_done")
        if hasattr(self, "splash_card") and self.splash_card.winfo_exists():
            self.splash_card.configure(border_color=self.BLU_BTN, border_width=2)
        self.splash_icon_lbl.configure(text="📡", text_color="#58a6ff")
        self.splash_title_lbl.configure(
            text=f"{len(found)} PS4s Encontrados!", text_color="#58a6ff"
        )
        self.splash_sub_lbl.configure(
            text="Escolha o console principal abaixo (os outros ficarão salvos no seletor):"
        )
        for child in self.splash_btn_frame.winfo_children():
            child.destroy()

        options = [
            f"PS4 #{idx + 1} — {ps4['ip']}:{ps4['port']} ({ps4['label']})"
            for idx, ps4 in enumerate(found)
        ]
        choice_menu = ctk.CTkOptionMenu(
            self.splash_btn_frame,
            values=options,
            font=("Segoe UI", 13),
            fg_color=self.BG_HEADER,
            button_color=self.BLU_BTN,
            button_hover_color=self.BLU,
            dropdown_fg_color=self.BG_CARD,
            dropdown_hover_color=self.BLU_BTN,
            text_color=self.TXT,
            corner_radius=8,
            width=360,
            height=38,
        )
        choice_menu.set(options[0])
        choice_menu.pack(pady=(4, 14))

        def confirm(*_):
            self.sound.play("click")
            sel_txt = choice_menu.get()
            chosen_idx = options.index(sel_txt) if sel_txt in options else 0
            self.discovered_ps4s = list(found)
            self.active_ps4 = found[chosen_idx]
            self._fade_to_main_screen()

        ctk.CTkButton(
            self.splash_btn_frame,
            text="✓ Conectar ao PS4 Selecionado",
            font=("Segoe UI", 13, "bold"),
            fg_color=self.GRN,
            hover_color=self.GRN_HOV,
            text_color="#ffffff",
            corner_radius=8,
            height=40,
            width=260,
            cursor="hand2",
            command=confirm,
        ).pack()

    def _prompt_manual_ip_from_splash(self):
        dlg = ctk.CTkToplevel(self.root)
        dlg.title("IP do PS4")
        dlg.configure(fg_color=self.BG_CARD)
        dlg.geometry("420x210")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()

        ctk.CTkLabel(
            dlg,
            text="⌨  Conectar por IP Manual",
            font=("Segoe UI", 15, "bold"),
            text_color="#58a6ff",
        ).pack(pady=(18, 6))
        ctk.CTkLabel(
            dlg,
            text="Ex: 192.168.1.20 ou 192.168.2.9:12801",
            font=("Segoe UI", 12),
            text_color=self.TXT_DIM,
        ).pack(pady=(0, 10))

        ip_entry = ctk.CTkEntry(
            dlg,
            font=("Consolas", 13),
            fg_color=self.BG_MAIN,
            border_color=self.BDR,
            text_color=self.TXT,
            corner_radius=8,
            height=36,
        )
        ip_entry.insert(0, DEFAULT_PS4_IP)
        ip_entry.pack(fill="x", padx=28, pady=(0, 16))
        ip_entry.focus_set()

        def submit(*_):
            raw = ip_entry.get().strip()
            if not raw:
                return
            port = 12801
            if ":" in raw:
                ip_part, port_part = raw.split(":", 1)
                if port_part.isdigit():
                    port = int(port_part)
                raw = ip_part.strip()
            entry = {"ip": raw, "port": port, "url": f"http://{raw}:{port}", "label": "Manual"}
            self.discovered_ps4s = [entry]
            self.active_ps4 = entry
            dlg.destroy()
            self.build_main_screen()

        ip_entry.bind("<Return>", submit)

        btns = ctk.CTkFrame(dlg, fg_color="transparent")
        btns.pack(fill="x", padx=28)
        ctk.CTkButton(
            btns,
            text="✓ Conectar",
            font=("Segoe UI", 13, "bold"),
            fg_color=self.GRN,
            hover_color=self.GRN_HOV,
            text_color="#ffffff",
            corner_radius=8,
            height=34,
            cursor="hand2",
            command=submit,
        ).pack(side="left")
        ctk.CTkButton(
            btns,
            text=self.tr("cancel_btn"),
            font=("Segoe UI", 13),
            fg_color=self.BG_HEADER,
            hover_color=self.BDR,
            text_color=self.TXT,
            corner_radius=8,
            height=34,
            cursor="hand2",
            command=dlg.destroy,
        ).pack(side="right")

    def _open_offline_mode(self):
        self.discovered_ps4s = []
        self.active_ps4 = None
        self.build_main_screen()

    # ------------------------------------------------------------------
    # Main Screen (Exact layout from User's Wireframe)
    # ------------------------------------------------------------------
    def build_main_screen(self):
        if self.splash_frame:
            self.splash_frame.destroy()
            self.splash_frame = None
        if self.main_frame:
            self.main_frame.destroy()

        self.main_frame = ctk.CTkFrame(self.container, fg_color=self.BG_MAIN, corner_radius=0)
        self.main_frame.pack(fill="both", expand=True, padx=16, pady=12)

        # 1. TOP PS4 SELECT BAR (Sempre visível no topo da tela principal, inclusive em Modo Offline)
        top_select_bar = ctk.CTkFrame(
            self.main_frame,
            fg_color=self.BG_CARD,
            border_color=self.BDR,
            border_width=1,
            corner_radius=10,
        )
        top_select_bar.pack(fill="x", pady=(0, 10))

        status_dot = "● Online" if self.active_ps4 else "● Offline"
        status_dot_col = "#3fb950" if self.active_ps4 else self.ORG
        ctk.CTkLabel(
            top_select_bar,
            text=status_dot,
            font=("Segoe UI", 11, "bold"),
            text_color=status_dot_col,
        ).pack(side="left", padx=(14, 10), pady=8)

        ctk.CTkLabel(
            top_select_bar,
            text=self.tr("console_ps4"),
            font=("Segoe UI", 12, "bold"),
            text_color=self.TXT,
        ).pack(side="left", padx=(0, 8), pady=8)

        if self.discovered_ps4s:
            values = [f"PS4 {p['ip']}:{p['port']} ({p['label']})" for p in self.discovered_ps4s]
        else:
            values = [self.tr("no_ps4_select")]
        values.extend([self.tr("rescan_select"), self.tr("manual_ip_select")])

        self.ps4_values = values
        self.ps4_combo = ctk.CTkOptionMenu(
            top_select_bar,
            values=values,
            font=("Segoe UI", 12),
            fg_color=self.BG_HEADER,
            button_color=self.BLU_BTN,
            button_hover_color=self.BLU,
            dropdown_fg_color=self.BG_CARD,
            dropdown_hover_color=self.BLU_BTN,
            text_color=self.TXT,
            corner_radius=8,
            height=32,
            command=self._on_ps4_combo_changed,
        )
        cur_idx = 0
        if self.active_ps4 and self.active_ps4 in self.discovered_ps4s:
            cur_idx = self.discovered_ps4s.index(self.active_ps4)
        self.ps4_combo.set(values[cur_idx])
        self.ps4_combo.pack(side="left", fill="x", expand=True, padx=(0, 12), pady=8)

        # 2. ACTION BUTTONS TOOLBAR (Botões táteis com ícones simples e cores estratégicas)
        toolbar = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 10))

        sec_btn_style = {
            "font": ("Segoe UI", 12, "bold"),
            "fg_color": self.BG_CARD,
            "hover_color": self.BG_HEADER,
            "text_color": self.TXT,
            "border_color": self.BDR,
            "border_width": 1,
            "corner_radius": 9,
            "height": 36,
            "cursor": "hand2",
        }

        ctk.CTkButton(
            toolbar,
            text=self.tr("add_pkg"),
            command=self.action_add_pkg,
            width=96,
            **sec_btn_style,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            toolbar,
            text=self.tr("add_folder"),
            command=self.action_add_folder,
            width=110,
            **sec_btn_style,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            toolbar,
            text=self.tr("refresh_games"),
            command=self.action_refresh_games,
            width=110,
            **sec_btn_style,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            toolbar,
            text=self.tr("settings_btn"),
            command=self.show_settings_modal,
            width=105,
            **sec_btn_style,
        ).pack(side="left", padx=(0, 8))

        self.send_btn = ctk.CTkButton(
            toolbar,
            text=self.tr("stop_send") if self.is_sending else self.tr("send_games"),
            font=("Segoe UI", 13, "bold"),
            fg_color=self.RED if self.is_sending else self.GRN,
            hover_color=self.RED_HOV if self.is_sending else self.GRN_HOV,
            text_color="#ffffff",
            corner_radius=9,
            height=36,
            width=175,
            cursor="hand2",
            command=self.action_toggle_send,
        )
        self.send_btn.pack(side="right")

        self.rescan_ps4_btn = ctk.CTkButton(
            toolbar,
            text=self.tr("rescan_ps4_btn"),
            font=("Segoe UI", 12, "bold"),
            fg_color=self.BLU_BTN,
            hover_color=self.BLU,
            text_color="#ffffff",
            corner_radius=9,
            height=36,
            width=130,
            cursor="hand2",
            command=self.show_splash_and_scan,
        )
        self.rescan_ps4_btn.pack(side="right", padx=(0, 8))

        # 3. UPPER TABLE: FILA DE ENVIO
        queue_header_bar = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        queue_header_bar.pack(fill="x", pady=(2, 4))

        self.queue_title_lbl = ctk.CTkLabel(
            queue_header_bar,
            text=self.tr("queue_title", count=0),
            font=("Segoe UI", 13, "bold"),
            text_color="#58a6ff",
        )
        self.queue_title_lbl.pack(side="left")

        ctk.CTkButton(
            queue_header_bar,
            text=self.tr("clear_queue"),
            font=("Segoe UI", 11, "bold"),
            fg_color=self.BG_HEADER,
            hover_color=self.BDR,
            text_color=self.TXT_DIM,
            corner_radius=7,
            height=26,
            width=120,
            cursor="hand2",
            command=self.action_clear_queue,
        ).pack(side="right")

        queue_box = ctk.CTkFrame(
            self.main_frame,
            fg_color=self.BG_CARD,
            border_color=self.BDR,
            border_width=1,
            corner_radius=10,
        )
        queue_box.pack(fill="both", expand=True, pady=(0, 10))

        q_cols_hdr = ctk.CTkFrame(queue_box, fg_color=self.BG_HEADER, height=32, corner_radius=0)
        q_cols_hdr.pack(fill="x", padx=2, pady=(2, 0))
        q_cols_hdr.pack_propagate(False)

        self._make_col_header(q_cols_hdr, self.tr("col_name"), 330, lambda: self.sort_queue_by("name"))
        self._make_col_header(q_cols_hdr, self.tr("col_size"), 100, lambda: self.sort_queue_by("size"))
        self._make_col_header(q_cols_hdr, self.tr("col_prog"), 210, None)
        self._make_col_header(q_cols_hdr, self.tr("col_speed"), 135, None)
        self._make_col_header(q_cols_hdr, self.tr("col_status"), 185, lambda: self.sort_queue_by("status"))
        self._make_col_header(q_cols_hdr, self.tr("col_actions"), 210, None, expand=True)

        self.queue_rows_frame = ctk.CTkScrollableFrame(
            queue_box,
            fg_color=self.BG_CARD,
            scrollbar_button_color=self.BG_HEADER,
            scrollbar_button_hover_color=self.BDR,
            height=195,
            corner_radius=8,
        )
        self.queue_rows_frame.pack(fill="both", expand=True, padx=2, pady=2)

        # 4. LOWER TABLE: JOGOS DISPONÍVEIS
        lib_header_bar = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        lib_header_bar.pack(fill="x", pady=(2, 4))

        self.lib_title_lbl = ctk.CTkLabel(
            lib_header_bar,
            text=self.tr("lib_title", count=0),
            font=("Segoe UI", 13, "bold"),
            text_color=self.TXT,
        )
        self.lib_title_lbl.pack(side="left")

        ctk.CTkLabel(
            lib_header_bar,
            text=self.tr("lib_tip"),
            font=("Segoe UI", 11),
            text_color=self.TXT_DIM,
        ).pack(side="left", padx=14)

        ctk.CTkButton(
            lib_header_bar,
            text=self.tr("queue_all_btn"),
            font=("Segoe UI", 11, "bold"),
            fg_color=self.BLU_BTN,
            hover_color=self.BLU,
            text_color="#ffffff",
            corner_radius=7,
            height=28,
            width=140,
            cursor="hand2",
            command=self.action_queue_all_valid,
        ).pack(side="right")

        # Barra de busca abaixo do título "Jogos disponíveis"
        lib_search_bar = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        lib_search_bar.pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(
            lib_search_bar,
            text=self.tr("search_lbl"),
            font=("Segoe UI", 14),
            text_color=self.TXT_DIM,
        ).pack(side="left", padx=(2, 6))

        self.search_entry = ctk.CTkEntry(
            lib_search_bar,
            textvariable=self.search_var,
            placeholder_text=self.tr("search_placeholder"),
            font=("Segoe UI", 12),
            fg_color=self.BG_CARD,
            border_color=self.BDR,
            text_color=self.TXT,
            corner_radius=8,
            height=32,
            width=360,
        )
        self.search_entry.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            lib_search_bar,
            text=self.tr("clear_search"),
            font=("Segoe UI", 12, "bold"),
            fg_color=self.BG_HEADER,
            hover_color=self.BDR,
            text_color=self.TXT_DIM,
            corner_radius=8,
            height=32,
            width=34,
            cursor="hand2",
            command=lambda: self.search_var.set(""),
        ).pack(side="left")

        lib_box = ctk.CTkFrame(
            self.main_frame,
            fg_color=self.BG_CARD,
            border_color=self.BDR,
            border_width=1,
            corner_radius=10,
        )
        lib_box.pack(fill="both", expand=True)

        l_cols_hdr = ctk.CTkFrame(lib_box, fg_color=self.BG_HEADER, height=30, corner_radius=0)
        l_cols_hdr.pack(fill="x", padx=2, pady=(2, 0))
        l_cols_hdr.pack_propagate(False)

        self._make_col_header(l_cols_hdr, f"{self.tr('col_lib_name')} ▲▼", 380, lambda: self.sort_library_by("name"))
        self._make_col_header(l_cols_hdr, f"{self.tr('col_lib_tid')} ▲▼", 145, lambda: self.sort_library_by("tid"))
        self._make_col_header(l_cols_hdr, f"{self.tr('col_lib_size')} ▲▼", 110, lambda: self.sort_library_by("size"))
        self._make_col_header(l_cols_hdr, f"{self.tr('col_lib_disk')} ▲▼", 150, lambda: self.sort_library_by("disk"))
        self._make_col_header(l_cols_hdr, self.tr("col_lib_actions"), 280, None, expand=True)

        self.lib_rows_frame = ctk.CTkScrollableFrame(
            lib_box,
            fg_color=self.BG_CARD,
            scrollbar_button_color=self.BG_HEADER,
            scrollbar_button_hover_color=self.BDR,
            height=195,
            corner_radius=8,
        )
        self.lib_rows_frame.pack(fill="both", expand=True, padx=2, pady=2)

        # 5. FOOTER STATUS BAR
        footer = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        footer.pack(fill="x", pady=(6, 0))

        ps4_txt = (
            f"PS4: {self.active_ps4['url']}"
            if self.active_ps4
            else "Modo Offline"
        )
        local_ip = get_local_ip(
            self.active_ps4["ip"] if self.active_ps4 else DEFAULT_PS4_IP,
            self.active_ps4["port"] if self.active_ps4 else 12801,
        )
        self.footer_lbl = ctk.CTkLabel(
            footer,
            text=f"● {ps4_txt}   |   HTTP PC: http://{local_ip}:{self.http_port}/   |   Pronto.",
            font=("Consolas", 11),
            text_color=self.TXT_DIM,
            anchor="w",
        )
        self.footer_lbl.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            footer,
            text="? Atalhos (F1)",
            font=("Segoe UI", 11, "bold"),
            fg_color="transparent",
            hover_color=self.BG_HEADER,
            text_color=self.TXT_DIM,
            corner_radius=6,
            height=24,
            width=105,
            cursor="hand2",
            command=self.show_shortcuts_help,
        ).pack(side="right")

        self.render_queue_rows()
        self.render_library_rows()

    def _make_col_header(self, parent, text: str, width: int, command, expand: bool = False):
        cell = ctk.CTkFrame(
            parent,
            fg_color=self.BG_HEADER,
            width=width,
            height=30,
            corner_radius=0,
        )
        if expand:
            cell.pack(side="left", fill="both", expand=True)
        else:
            cell.pack(side="left", fill="y")
        cell.pack_propagate(False)

        lbl = ctk.CTkLabel(
            cell,
            text=text,
            font=("Segoe UI", 11, "bold"),
            text_color=self.TXT,
            anchor="w",
            padx=8,
            cursor="hand2" if command else "arrow",
        )
        lbl.pack(fill="both", expand=True)
        if command:
            lbl.bind("<Button-1>", lambda e: command())

    # ------------------------------------------------------------------
    # Rendering Upper Table: Queue Rows
    # ------------------------------------------------------------------
    def render_queue_rows(self):
        if not self.main_frame or not self.main_frame.winfo_exists():
            return
        for child in self.queue_rows_frame.winfo_children():
            child.destroy()

        self.queue_row_widgets = []
        self.queue_title_lbl.configure(text=self.tr("queue_title", count=len(self.queue_items)))

        if not self.queue_items:
            ctk.CTkLabel(
                self.queue_rows_frame,
                text=self.tr("empty_queue"),
                font=("Segoe UI", 12),
                text_color=self.TXT_DIM,
                pady=36,
            ).pack(fill="x")
            return

        for idx, item in enumerate(self.queue_items):
            is_sel = item["path"] in self.selected_queue_paths
            row_bg = self.BG_ROW_SEL if is_sel else (self.BG_ROW_A if idx % 2 == 0 else self.BG_ROW_B)

            row = ctk.CTkFrame(
                self.queue_rows_frame,
                fg_color=row_bg,
                border_color=self.BDR,
                border_width=1,
                corner_radius=8,
                height=42,
            )
            row.pack(fill="x", pady=2)
            row.pack_propagate(False)

            # Col 1: nome do jogo (330px)
            c_name = ctk.CTkFrame(row, fg_color=row_bg, width=330, corner_radius=0)
            c_name.pack(side="left", fill="y", padx=(4, 0), pady=2)
            c_name.pack_propagate(False)

            tid_prefix = f"[{item['title_id']}] " if item.get("title_id") else ""
            lbl_name = ctk.CTkLabel(
                c_name,
                text=f"{idx + 1}. {tid_prefix}{item['display_name']}",
                font=("Segoe UI", 12, "bold" if item["status"] == "enviando" else "normal"),
                text_color="#58a6ff" if item["status"] == "enviando" else self.TXT,
                fg_color=row_bg,
                anchor="w",
                padx=8,
                cursor="hand2",
            )
            lbl_name.pack(fill="both", expand=True)

            # Col 2: tamanho (100px)
            c_size = ctk.CTkFrame(row, fg_color=row_bg, width=100, corner_radius=0)
            c_size.pack(side="left", fill="y", pady=2)
            c_size.pack_propagate(False)
            lbl_size = ctk.CTkLabel(
                c_size,
                text=format_size(item["size"]),
                font=("Consolas", 11),
                text_color=self.TXT_DIM,
                fg_color=row_bg,
                anchor="e",
                padx=8,
            )
            lbl_size.pack(fill="both", expand=True)

            # Col 3: progresso (210px)
            c_prog = ctk.CTkFrame(row, fg_color=row_bg, width=210, corner_radius=0)
            c_prog.pack(side="left", fill="y", pady=2)
            c_prog.pack_propagate(False)

            pct = max(0, min(100, int(item.get("progress", 0))))
            bar_color = self.RED if item["status"] == "erro" else (self.GRN if pct >= 100 else self.BLU_BTN)
            p_bar = ctk.CTkProgressBar(
                c_prog,
                width=140,
                height=10,
                corner_radius=5,
                fg_color="#0d1117",
                progress_color=bar_color,
            )
            p_bar.set(pct / 100.0)
            p_bar.pack(side="left", padx=(10, 6), pady=14)

            lbl_pct = ctk.CTkLabel(
                c_prog,
                text=f"{pct}%",
                font=("Consolas", 11, "bold"),
                text_color=self.TXT,
                fg_color=row_bg,
                width=40,
            )
            lbl_pct.pack(side="left")

            # Col 4: velocidade (135px)
            c_speed = ctk.CTkFrame(row, fg_color=row_bg, width=135, corner_radius=0)
            c_speed.pack(side="left", fill="y", pady=2)
            c_speed.pack_propagate(False)
            lbl_speed = ctk.CTkLabel(
                c_speed,
                text=item.get("speed_text", "0.00 MB/s"),
                font=("Consolas", 11),
                text_color=self.TXT,
                fg_color=row_bg,
                anchor="center",
            )
            lbl_speed.pack(fill="both", expand=True)

            # Col 5: status (185px)
            c_status = ctk.CTkFrame(row, fg_color=row_bg, width=185, corner_radius=0)
            c_status.pack(side="left", fill="y", pady=2)
            c_status.pack_propagate(False)

            bg_widgets = [row, c_name, lbl_name, c_size, lbl_size, c_prog, lbl_pct, c_speed, lbl_speed, c_status]

            st = item["status"]
            if st == "erro":
                err_btn = ctk.CTkButton(
                    c_status,
                    text=self.tr("st_error_more"),
                    font=("Segoe UI", 11, "bold"),
                    fg_color=self.RED,
                    hover_color=self.RED_HOV,
                    text_color="#ffffff",
                    corner_radius=7,
                    height=26,
                    cursor="hand2",
                    command=lambda it=item: self.show_error_details_modal(it),
                )
                err_btn.pack(fill="x", padx=10, pady=6)
            else:
                st_map = {
                    "pendente": (self.tr("st_pending"), self.TXT_DIM),
                    "enviando": (self.tr("st_sending"), "#58a6ff"),
                    "concluido": (self.tr("st_done"), "#3fb950"),
                }
                st_label, st_color = st_map.get(st, (st, self.TXT))
                lbl_st = ctk.CTkLabel(
                    c_status,
                    text=st_label,
                    font=("Segoe UI", 11, "bold"),
                    text_color=st_color,
                    fg_color=row_bg,
                    anchor="center",
                )
                lbl_st.pack(fill="both", expand=True)
                bg_widgets.append(lbl_st)

            # Col 6: ações táteis simples
            c_act = ctk.CTkFrame(row, fg_color=row_bg, corner_radius=0)
            c_act.pack(side="left", fill="both", expand=True, padx=4, pady=2)
            bg_widgets.append(c_act)

            self.queue_row_widgets.append((item["path"], idx, bg_widgets))

            small_btn = {
                "font": ("Segoe UI", 12, "bold"),
                "fg_color": self.BG_HEADER,
                "hover_color": self.BDR,
                "text_color": self.TXT,
                "corner_radius": 7,
                "width": 30,
                "height": 26,
                "cursor": "hand2",
            }

            ctk.CTkButton(
                c_act, text="⏫", command=lambda i=idx: self.move_queue_item(i, 0), **small_btn
            ).pack(side="left", padx=2, pady=6)
            ctk.CTkButton(
                c_act, text="↑", command=lambda i=idx: self.move_queue_item(i, i - 1), **small_btn
            ).pack(side="left", padx=2, pady=6)
            ctk.CTkButton(
                c_act, text="↓", command=lambda i=idx: self.move_queue_item(i, i + 1), **small_btn
            ).pack(side="left", padx=2, pady=6)

            if item["status"] == "erro":
                ctk.CTkButton(
                    c_act, text="↺", command=lambda it=item: self.retry_queue_item(it), **small_btn
                ).pack(side="left", padx=2, pady=6)

            ctk.CTkButton(
                c_act,
                text="✕",
                font=("Segoe UI", 12, "bold"),
                fg_color="#3d1e20",
                hover_color=self.RED,
                text_color="#ff7b72",
                corner_radius=7,
                width=30,
                height=26,
                cursor="hand2",
                command=lambda it=item: self.remove_from_queue(it),
            ).pack(side="left", padx=2, pady=6)

            for w in (row, lbl_name, lbl_size, lbl_speed):
                w.bind("<Button-1>", lambda e, i=idx, it=item: self._on_queue_row_click(e, i, it))
                w.bind("<Double-Button-1>", lambda e, it=item: self._on_queue_row_double_click(it))
                w.bind("<B1-Motion>", lambda e, i=idx: self._on_queue_drag_motion(e, i))
                w.bind("<ButtonRelease-1>", lambda e, i=idx: self._on_queue_drag_release(e, i))
                w.bind("<Button-3>", lambda e, i=idx, it=item: self._show_queue_context_menu(e, i, it))

    # ------------------------------------------------------------------
    # Rendering Lower Table: Available Games Library Rows
    # ------------------------------------------------------------------
    def render_library_rows(self):
        if not self.main_frame or not self.main_frame.winfo_exists():
            return
        for child in self.lib_rows_frame.winfo_children():
            child.destroy()

        self.lib_row_widgets = []
        records = self.store.get_visible_records(self.search_var.get())
        lcol = self.lib_sort_state["col"]
        lasc = self.lib_sort_state["asc"]
        if lcol == "name":
            records.sort(key=lambda r: (r.get("display_name") or "").lower(), reverse=not lasc)
        elif lcol == "tid":
            records.sort(
                key=lambda r: (
                    r.get("pkg_type_order", 0),
                    (r.get("title_id") or "").lower(),
                    (r.get("display_name") or "").lower(),
                ),
                reverse=not lasc,
            )
        elif lcol == "disk":
            records.sort(
                key=lambda r: (
                    (r.get("disk_status") or "").lower(),
                    (r.get("display_name") or "").lower(),
                ),
                reverse=not lasc,
            )
        else:
            records.sort(
                key=lambda r: (r.get("size", 0), (r.get("display_name") or "").lower()),
                reverse=not lasc,
            )
        self.lib_title_lbl.configure(text=self.tr("lib_title", count=len(records)))

        queued_paths = {LibraryStore._norm(x["path"]) for x in self.queue_items}

        for idx, rec in enumerate(records):
            norm_p = LibraryStore._norm(rec["path"])
            is_sel = norm_p in self.selected_lib_paths
            in_queue = norm_p in queued_paths
            row_bg = self.BG_ROW_SEL if is_sel else (self.BG_ROW_A if idx % 2 == 0 else self.BG_ROW_B)

            row = ctk.CTkFrame(
                self.lib_rows_frame,
                fg_color=row_bg,
                border_color=self.BDR,
                border_width=1,
                corner_radius=8,
                height=40,
            )
            row.pack(fill="x", pady=2)
            row.pack_propagate(False)

            # Col 1: nome do jogo (380px)
            c_name = ctk.CTkFrame(row, fg_color=row_bg, width=380, corner_radius=0)
            c_name.pack(side="left", fill="y", padx=(4, 0), pady=2)
            c_name.pack_propagate(False)

            q_tag = self.tr("tag_in_queue") if in_queue else ""
            lbl_name = ctk.CTkLabel(
                c_name,
                text=f"{rec['display_name']}{q_tag}",
                font=("Segoe UI", 12, "bold" if in_queue else "normal"),
                text_color="#58a6ff" if in_queue else self.TXT,
                fg_color=row_bg,
                anchor="w",
                padx=8,
                cursor="hand2",
            )
            lbl_name.pack(fill="both", expand=True)

            # Col 2: title id / tipo (145px)
            c_tid = ctk.CTkFrame(row, fg_color=row_bg, width=145, corner_radius=0)
            c_tid.pack(side="left", fill="y", pady=2)
            c_tid.pack_propagate(False)
            tid_text = f"{rec.get('title_id') or '---'} • {rec.get('pkg_type', 'Jogo')}"
            lbl_tid = ctk.CTkLabel(
                c_tid,
                text=tid_text,
                font=("Consolas", 11),
                text_color=self.TXT_DIM,
                fg_color=row_bg,
                anchor="center",
            )
            lbl_tid.pack(fill="both", expand=True)

            # Col 3: tamanho (110px)
            c_size = ctk.CTkFrame(row, fg_color=row_bg, width=110, corner_radius=0)
            c_size.pack(side="left", fill="y", pady=2)
            c_size.pack_propagate(False)
            lbl_size = ctk.CTkLabel(
                c_size,
                text=format_size(rec.get("size", 0)),
                font=("Consolas", 11),
                text_color=self.TXT_DIM,
                fg_color=row_bg,
                anchor="e",
                padx=8,
            )
            lbl_size.pack(fill="both", expand=True)

            # Col 4: status no disco (150px)
            c_dstat = ctk.CTkFrame(row, fg_color=row_bg, width=150, corner_radius=0)
            c_dstat.pack(side="left", fill="y", pady=2)
            c_dstat.pack_propagate(False)
            d_status = rec.get("disk_status", "OK")
            d_color = "#3fb950" if d_status.startswith("OK") else self.ORG
            lbl_dstat = ctk.CTkLabel(
                c_dstat,
                text=d_status,
                font=("Segoe UI", 11, "bold"),
                text_color=d_color,
                fg_color=row_bg,
                anchor="center",
            )
            lbl_dstat.pack(fill="both", expand=True)

            # Col 5: funções de crud (biblioteca)
            c_act = ctk.CTkFrame(row, fg_color=row_bg, corner_radius=0)
            c_act.pack(side="left", fill="both", expand=True, padx=4, pady=2)

            bg_widgets = [row, c_name, lbl_name, c_tid, lbl_tid, c_size, lbl_size, c_dstat, lbl_dstat, c_act]
            self.lib_row_widgets.append((norm_p, idx, bg_widgets))

            ctk.CTkButton(
                c_act,
                text=self.tr("btn_to_queue"),
                font=("Segoe UI", 11, "bold"),
                fg_color=self.BLU_BTN if not in_queue else self.BG_HEADER,
                hover_color=self.BLU if not in_queue else self.BDR,
                text_color="#ffffff" if not in_queue else self.TXT_DIM,
                corner_radius=7,
                width=74,
                height=26,
                cursor="hand2",
                command=lambda r=rec: self.add_record_to_queue(r),
            ).pack(side="left", padx=3, pady=5)

            ctk.CTkButton(
                c_act,
                text=self.tr("btn_rename"),
                font=("Segoe UI", 12, "bold"),
                fg_color=self.BG_HEADER,
                hover_color=self.BDR,
                text_color=self.TXT,
                corner_radius=7,
                width=32,
                height=26,
                cursor="hand2",
                command=lambda r=rec: self.action_rename_record(r),
            ).pack(side="left", padx=3, pady=5)

            ctk.CTkButton(
                c_act,
                text=self.tr("btn_remove"),
                font=("Segoe UI", 12, "bold"),
                fg_color="#3d1e20",
                hover_color=self.RED,
                text_color="#ff7b72",
                corner_radius=7,
                width=32,
                height=26,
                cursor="hand2",
                command=lambda r=rec: self.action_remove_record(r),
            ).pack(side="left", padx=3, pady=5)

            for w in (row, lbl_name, lbl_tid, lbl_size, lbl_dstat):
                w.bind("<Button-1>", lambda e, r=rec: self._on_lib_row_click(e, r))
                w.bind("<Double-Button-1>", lambda e, r=rec: self.add_record_to_queue(r))
                w.bind("<Button-3>", lambda e, r=rec: self._show_lib_context_menu(e, r))

    # ------------------------------------------------------------------
    # Modal "Saber mais" (Diagnóstico Detalhado de Erro)
    # ------------------------------------------------------------------
    def show_error_details_modal(self, item: dict):
        info = explain_ps4_error(item.get("error_code", ""), item.get("error_msg", ""))

        dlg = ctk.CTkToplevel(self.root)
        dlg.title("Diagnóstico do Erro")
        dlg.configure(fg_color=self.BG_CARD)
        dlg.geometry("580x380")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()

        hdr = ctk.CTkFrame(dlg, fg_color="#2b1115", corner_radius=0)
        hdr.pack(fill="x")
        ctk.CTkLabel(
            hdr,
            text=f"⚠  {info['title']}",
            font=("Segoe UI", 14, "bold"),
            text_color="#ff7b72",
            anchor="w",
        ).pack(fill="x", padx=18, pady=(12, 2))
        ctk.CTkLabel(
            hdr,
            text=f"Jogo: {item['display_name']} ({item.get('title_id') or 'Sem Title ID'})",
            font=("Segoe UI", 11),
            text_color=self.TXT_DIM,
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 12))

        body = ctk.CTkFrame(dlg, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=14)

        ctk.CTkLabel(
            body,
            text="O que aconteceu:",
            font=("Segoe UI", 12, "bold"),
            text_color=self.TXT,
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            body,
            text=info["desc"],
            font=("Segoe UI", 11),
            text_color=self.TXT_DIM,
            justify="left",
            wraplength=520,
            anchor="w",
        ).pack(fill="x", pady=(2, 12))

        ctk.CTkLabel(
            body,
            text="Como resolver:",
            font=("Segoe UI", 12, "bold"),
            text_color="#58a6ff",
            anchor="w",
        ).pack(fill="x")

        sol_box = ctk.CTkFrame(
            body,
            fg_color=self.BG_MAIN,
            border_color=self.BDR,
            border_width=1,
            corner_radius=10,
        )
        sol_box.pack(fill="x", pady=(6, 12))
        ctk.CTkLabel(
            sol_box,
            text=info["solution"],
            font=("Segoe UI", 11),
            text_color=self.TXT,
            justify="left",
            wraplength=500,
            anchor="w",
        ).pack(fill="x", padx=12, pady=10)

        btns = ctk.CTkFrame(dlg, fg_color="transparent")
        btns.pack(fill="x", padx=20, pady=(0, 14))

        ctk.CTkButton(
            btns,
            text="↺ Reenviar Agora",
            font=("Segoe UI", 12, "bold"),
            fg_color=self.GRN,
            hover_color=self.GRN_HOV,
            text_color="#ffffff",
            corner_radius=8,
            height=34,
            cursor="hand2",
            command=lambda: (dlg.destroy(), self.retry_queue_item(item)),
        ).pack(side="left")

        ctk.CTkButton(
            btns,
            text="Fechar",
            font=("Segoe UI", 12),
            fg_color=self.BG_HEADER,
            hover_color=self.BDR,
            text_color=self.TXT,
            corner_radius=8,
            height=34,
            cursor="hand2",
            command=dlg.destroy,
        ).pack(side="right")

    # ------------------------------------------------------------------
    # Queue & Library Actions (CRUD + Reordering + Shortcuts)
    # ------------------------------------------------------------------
    def add_record_to_queue(self, rec: dict, to_top: bool = False):
        norm_p = LibraryStore._norm(rec["path"])
        for existing in self.queue_items:
            if LibraryStore._norm(existing["path"]) == norm_p:
                if existing["status"] == "erro":
                    self.retry_queue_item(existing)
                return

        q_item = {
            "name": os.path.basename(rec["path"]),
            "display_name": rec.get("display_name") or os.path.basename(rec["path"]),
            "path": rec["path"],
            "parts": list(rec.get("parts") or [rec["path"]]),
            "size": rec.get("size", 0),
            "title_id": rec.get("title_id", ""),
            "content_id": rec.get("content_id", ""),
            "pkg_type": rec.get("pkg_type", "Jogo"),
            "pkg_type_order": rec.get("pkg_type_order", 0),
            "valid_magic": rec.get("valid_magic", True),
            "exists": rec.get("exists", True),
            "progress": 0,
            "speed_text": "0.00 MB/s",
            "status": "pendente",
            "error_code": "",
            "error_msg": "",
        }
        if to_top:
            # Insere logo após qualquer item que já esteja "enviando" no momento
            insert_at = 1 if (self.queue_items and self.queue_items[0]["status"] == "enviando") else 0
            self.queue_items.insert(insert_at, q_item)
        else:
            self.queue_items.append(q_item)

        self.sound.play("queue_add")
        self.render_queue_rows()
        self.render_library_rows()

    def action_queue_all_valid(self):
        records = self.store.get_visible_records(self.search_var.get())
        added = 0
        for rec in records:
            if rec.get("exists") and rec.get("size", 0) > 0:
                before = len(self.queue_items)
                self.add_record_to_queue(rec)
                if len(self.queue_items) > before:
                    added += 1
        if added > 0:
            self.sound.play("queue_add")
        self._set_footer(f"{added} jogo(s) adicionado(s) à fila de envio.")

    def remove_from_queue(self, item: dict):
        if item["status"] == "enviando" and self.is_sending:
            self.sound.play("error")
            messagebox.showwarning(
                "Envio em andamento",
                "Este jogo está sendo transferido agora. Pause ou aguarde antes de removê-lo da fila.",
                parent=self.root,
            )
            return
        self.sound.play("remove")
        self.queue_items = [x for x in self.queue_items if x is not item]
        self.selected_queue_paths.discard(item["path"])
        self.render_queue_rows()
        self.render_library_rows()

    def retry_queue_item(self, item: dict):
        item["status"] = "pendente"
        item["progress"] = 0
        item["speed_text"] = "0.00 MB/s"
        item["error_code"] = ""
        item["error_msg"] = ""
        self.render_queue_rows()

    def move_queue_item(self, from_idx: int, to_idx: int):
        if from_idx < 0 or from_idx >= len(self.queue_items):
            return
        to_idx = max(0, min(len(self.queue_items) - 1, to_idx))
        if from_idx == to_idx:
            return
        if self.is_sending and (
            self.queue_items[from_idx]["status"] == "enviando"
            or self.queue_items[to_idx]["status"] == "enviando"
        ):
            return
        item = self.queue_items.pop(from_idx)
        self.queue_items.insert(to_idx, item)
        self.sound.play("click")
        self.render_queue_rows()

    def sort_queue_by(self, col: str):
        if self.sort_state["col"] == col:
            self.sort_state["asc"] = not self.sort_state["asc"]
        else:
            self.sort_state["col"] = col
            self.sort_state["asc"] = True

        asc = self.sort_state["asc"]
        sending = [x for x in self.queue_items if x["status"] == "enviando"]
        others = [x for x in self.queue_items if x["status"] != "enviando"]

        if col == "name":
            others.sort(key=lambda x: x["display_name"].lower(), reverse=not asc)
        elif col == "size":
            others.sort(key=lambda x: (x["size"], x["display_name"].lower()), reverse=not asc)
        elif col == "status":
            others.sort(key=lambda x: x["status"], reverse=not asc)
        elif col == "type":
            others.sort(key=lambda x: (x.get("pkg_type_order", 0), x["size"]))

        self.queue_items = sending + others
        self.sound.play("click")
        self.render_queue_rows()

    def sort_library_by(self, col: str):
        if self.lib_sort_state["col"] == col:
            self.lib_sort_state["asc"] = not self.lib_sort_state["asc"]
        else:
            self.lib_sort_state["col"] = col
            self.lib_sort_state["asc"] = True
        self.sound.play("click")
        self.render_library_rows()

    def _on_sort_combo_changed(self, _event=None):
        sel = self.sort_combo.current()
        sending = [x for x in self.queue_items if x["status"] == "enviando"]
        others = [x for x in self.queue_items if x["status"] != "enviando"]
        if sel == 0:
            others.sort(key=lambda x: (x["size"], x["display_name"].lower()))
        elif sel == 1:
            others.sort(key=lambda x: (-x["size"], x["display_name"].lower()))
        elif sel == 2:
            others.sort(key=lambda x: x["display_name"].lower())
        elif sel == 3:
            others.sort(key=lambda x: (x.get("pkg_type_order", 0), x["title_id"], x["size"]))
        self.queue_items = sending + others
        self.sound.play("click")
        self.render_queue_rows()

    def sort_library_by(self, col: str):
        if self.lib_sort_state["col"] == col:
            self.lib_sort_state["asc"] = not self.lib_sort_state["asc"]
        else:
            self.lib_sort_state["col"] = col
            self.lib_sort_state["asc"] = True
        self.sound.play("click")
        self.render_library_rows()

    def action_clear_queue(self):
        self.sound.play("click")
        self.queue_items = [x for x in self.queue_items if x["status"] == "enviando"]
        self.selected_queue_paths.clear()
        self.render_queue_rows()
        self.render_library_rows()

    def action_add_pkg(self):
        self.sound.play("click")
        paths = filedialog.askopenfilenames(
            title="Selecionar arquivo(s) PKG",
            initialdir=self.base_dir,
            filetypes=[("Pacotes PS4", "*.pkg"), ("Todos os arquivos", "*.*")],
            parent=self.root,
        )
        if not paths:
            return
        for p in paths:
            self.store.add_pkg_file(p)
        self.sound.play("queue_add")
        self.render_library_rows()
        self._set_footer(f"{len(paths)} arquivo(s) PKG adicionado(s) à biblioteca.")

    def action_add_folder(self):
        self.sound.play("click")
        folder = filedialog.askdirectory(
            title="Selecionar pasta com jogos PKG",
            initialdir=self.base_dir,
            parent=self.root,
        )
        if not folder:
            return
        added = self.store.add_folder(folder)
        self.sound.play("queue_add")
        self.render_library_rows()
        self._set_footer(f"Pasta adicionada: '{folder}' ({added} novos PKGs detectados).")

    def action_refresh_games(self):
        self.sound.play("click")
        self.store.refresh_from_disk(restore_removed=True)
        self.render_library_rows()
        self.render_queue_rows()
        self._set_footer("Lista de jogos disponíveis sincronizada com o disco.")

    def action_rename_record(self, rec: dict):
        # Bloqueia renomear no disco caso esteja sendo enviado agora
        for q in self.queue_items:
            if LibraryStore._norm(q["path"]) == LibraryStore._norm(rec["path"]) and q["status"] == "enviando":
                messagebox.showwarning(
                    "Arquivo em uso",
                    "Não é possível renomear um arquivo enquanto ele está sendo enviado para o PS4.",
                    parent=self.root,
                )
                return

        dlg = ctk.CTkToplevel(self.root)
        dlg.title("Renomear Jogo (F2)")
        dlg.configure(fg_color=self.BG_CARD)
        dlg.geometry("440x200")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()

        ctk.CTkLabel(
            dlg,
            text="✎  Renomear Jogo",
            font=("Segoe UI", 15, "bold"),
            text_color="#58a6ff",
        ).pack(pady=(18, 10))

        name_entry = ctk.CTkEntry(
            dlg,
            font=("Segoe UI", 13),
            fg_color=self.BG_MAIN,
            border_color=self.BDR,
            text_color=self.TXT,
            corner_radius=8,
            height=36,
        )
        name_entry.insert(0, rec.get("display_name", ""))
        name_entry.pack(fill="x", padx=26, pady=(0, 16))
        name_entry.focus_set()

        result_holder = {"name": None}

        def confirm_rename(*_):
            result_holder["name"] = name_entry.get()
            dlg.destroy()

        name_entry.bind("<Return>", confirm_rename)
        btns = ctk.CTkFrame(dlg, fg_color="transparent")
        btns.pack(fill="x", padx=26)
        ctk.CTkButton(
            btns,
            text="✓ Salvar",
            font=("Segoe UI", 12, "bold"),
            fg_color=self.GRN,
            hover_color=self.GRN_HOV,
            text_color="#ffffff",
            corner_radius=8,
            height=34,
            cursor="hand2",
            command=confirm_rename,
        ).pack(side="left")
        ctk.CTkButton(
            btns,
            text=self.tr("cancel_btn"),
            font=("Segoe UI", 12),
            fg_color=self.BG_HEADER,
            hover_color=self.BDR,
            text_color=self.TXT,
            corner_radius=8,
            height=34,
            cursor="hand2",
            command=dlg.destroy,
        ).pack(side="right")

        self.root.wait_window(dlg)
        new_name = result_holder["name"]
        if not new_name or new_name.strip() == rec.get("display_name"):
            return

        rename_disk = messagebox.askyesno(
            "Renomear no Disco?",
            "Deseja renomear também o arquivo .pkg original dentro da pasta do Windows?\n\n"
            "• Sim: Renomeia o arquivo .pkg no HD e na lista.\n"
            "• Não: Muda apenas o nome de exibição na lista.",
            parent=self.root,
        )
        old_norm = LibraryStore._norm(rec["path"])
        ok, msg, updated_path = self.store.rename_record(rec["path"], new_name, rename_on_disk=rename_disk)
        if not ok:
            messagebox.showerror("Erro ao renomear", msg, parent=self.root)
            return

        for q in self.queue_items:
            if LibraryStore._norm(q["path"]) == old_norm:
                q["path"] = updated_path
                if len(q["parts"]) == 1:
                    q["parts"] = [updated_path]
                q["display_name"] = new_name.strip()
                q["name"] = os.path.basename(updated_path)

        self.render_library_rows()
        self.render_queue_rows()
        self._set_footer(msg)

    def action_remove_record(self, rec: dict):
        self.sound.play("remove")
        self.store.remove_record(rec["path"])
        self.selected_lib_paths.discard(LibraryStore._norm(rec["path"]))
        self.render_library_rows()
        self._set_footer(f"'{rec['display_name']}' retirado da lista de jogos disponíveis.")

    # ------------------------------------------------------------------
    # Mouse & Keyboard Shortcut Handlers
    # ------------------------------------------------------------------
    def _refresh_queue_selection_colors(self):
        for path, idx, widgets in getattr(self, "queue_row_widgets", []):
            is_sel = path in self.selected_queue_paths
            row_bg = self.BG_ROW_SEL if is_sel else (self.BG_ROW_A if idx % 2 == 0 else self.BG_ROW_B)
            for w in widgets:
                if w.winfo_exists():
                    w.configure(fg_color=row_bg)

    def _refresh_lib_selection_colors(self):
        for norm_p, idx, widgets in getattr(self, "lib_row_widgets", []):
            is_sel = norm_p in self.selected_lib_paths
            row_bg = self.BG_ROW_SEL if is_sel else (self.BG_ROW_A if idx % 2 == 0 else self.BG_ROW_B)
            for w in widgets:
                if w.winfo_exists():
                    w.configure(fg_color=row_bg)

    def _on_queue_row_click(self, event, idx: int, item: dict):
        self.root.focus_set()
        self.last_focused_panel = "queue"
        self.drag_source_index = idx
        ctrl = (event.state & 0x0004) != 0
        if not ctrl:
            self.selected_queue_paths = {item["path"]}
        else:
            if item["path"] in self.selected_queue_paths:
                self.selected_queue_paths.remove(item["path"])
            else:
                self.selected_queue_paths.add(item["path"])
        # Atualiza cores in-place sem destruir os widgets (preserva Double-Click e Drag & Drop!)
        self._refresh_queue_selection_colors()

    def _on_queue_row_double_click(self, item: dict):
        if item["status"] == "erro":
            self.show_error_details_modal(item)
        elif item["status"] == "pendente":
            self.remove_from_queue(item)

    def _on_queue_drag_motion(self, _event, _idx: int):
        pass

    def _on_queue_drag_release(self, event, idx: int):
        if self.drag_source_index is None:
            return
        y_rel = event.widget.winfo_rooty() - self.queue_rows_frame.winfo_rooty() + event.y
        target_idx = max(0, min(len(self.queue_items) - 1, int(y_rel // 38)))
        if target_idx != idx:
            self.move_queue_item(idx, target_idx)
        self.drag_source_index = None

    def _on_lib_row_click(self, event, rec: dict):
        self.root.focus_set()
        self.last_focused_panel = "lib"
        norm_p = LibraryStore._norm(rec["path"])
        ctrl = (event.state & 0x0004) != 0
        if not ctrl:
            self.selected_lib_paths = {norm_p}
        else:
            if norm_p in self.selected_lib_paths:
                self.selected_lib_paths.remove(norm_p)
            else:
                self.selected_lib_paths.add(norm_p)
        # Atualiza cores in-place sem destruir os widgets (preserva o evento de Double-Click!)
        self._refresh_lib_selection_colors()

    def _show_lib_context_menu(self, event, rec: dict):
        menu = tk.Menu(self.root, tearoff=0, bg=self.BG_HEADER, fg=self.TXT, activebackground=self.BLU_BTN)
        menu.add_command(label="➕ Enviar para a Fila", command=lambda: self.add_record_to_queue(rec))
        menu.add_command(
            label="⏫ Enviar como 1º da Fila (Prioridade)",
            command=lambda: self.add_record_to_queue(rec, to_top=True),
        )
        menu.add_separator()
        menu.add_command(label="✏️ Renomear (F2)", command=lambda: self.action_rename_record(rec))
        menu.add_command(
            label="📂 Abrir local do arquivo no Explorer",
            command=lambda: self._open_in_explorer(rec["path"]),
        )
        menu.add_command(
            label="🔍 Checar se já está instalado no PS4",
            command=lambda: self._check_installed_on_ps4(rec),
        )
        menu.add_separator()
        menu.add_command(label="🗑️ Retirar da lista (Del)", command=lambda: self.action_remove_record(rec))
        menu.tk_popup(event.x_root, event.y_root)

    def _show_queue_context_menu(self, event, idx: int, item: dict):
        menu = tk.Menu(self.root, tearoff=0, bg=self.BG_HEADER, fg=self.TXT, activebackground=self.BLU_BTN)
        menu.add_command(label="⏫ Mover para o Topo", command=lambda: self.move_queue_item(idx, 0))
        menu.add_command(label="⬆️ Subir Posição (Alt+↑)", command=lambda: self.move_queue_item(idx, idx - 1))
        menu.add_command(label="⬇️ Descer Posição (Alt+↓)", command=lambda: self.move_queue_item(idx, idx + 1))
        if item["status"] == "erro":
            menu.add_separator()
            menu.add_command(
                label="ℹ️ Saber mais sobre o erro", command=lambda: self.show_error_details_modal(item)
            )
            menu.add_command(label="🔄 Tentar novamente", command=lambda: self.retry_queue_item(item))
        menu.add_separator()
        menu.add_command(label="✖️ Remover da Fila (Del)", command=lambda: self.remove_from_queue(item))
        menu.tk_popup(event.x_root, event.y_root)

    def _open_in_explorer(self, path: str):
        if os.path.exists(path):
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])

    def _check_installed_on_ps4(self, rec: dict):
        if not self.active_ps4:
            messagebox.showinfo("Modo Offline", "Conecte a um PS4 primeiro.", parent=self.root)
            return
        tid = rec.get("title_id")
        if not tid:
            messagebox.showinfo(
                "Sem Title ID",
                "Não foi possível extrair um código CUSA/SCUS do cabeçalho deste arquivo.",
                parent=self.root,
            )
            return
        try:
            resp = post_json_ps4(self.active_ps4["url"], "/api/is_exists", {"title_id": tid}, timeout=5)
            exists = str(resp.get("exists", "")).lower() == "true"
            if exists:
                sz = format_size(int(resp.get("size") or 0))
                messagebox.showinfo(
                    "Já Instalado no PS4",
                    f"✅ O jogo '{rec['display_name']}' ({tid}) JÁ ESTÁ instalado no PS4 ({sz}).",
                    parent=self.root,
                )
            else:
                messagebox.showinfo(
                    "Não Instalado",
                    f"ℹ️ O jogo '{rec['display_name']}' ({tid}) ainda NÃO está instalado no PS4.",
                    parent=self.root,
                )
        except Exception as exc:
            messagebox.showerror("Erro ao consultar PS4", str(exc), parent=self.root)

    def _bind_shortcuts(self):
        self.root.bind_all("<Control-o>", lambda e: self.action_add_pkg())
        self.root.bind_all("<Control-O>", lambda e: self.action_add_pkg())
        self.root.bind_all("<Control-d>", lambda e: self.action_add_folder())
        self.root.bind_all("<Control-D>", lambda e: self.action_add_folder())
        self.root.bind_all("<F5>", lambda e: self.action_refresh_games())
        self.root.bind_all("<Control-r>", lambda e: self.action_refresh_games())
        self.root.bind_all("<Control-R>", lambda e: self.action_refresh_games())
        self.root.bind_all("<F9>", lambda e: self.action_toggle_send())
        self.root.bind_all("<Control-Return>", lambda e: self.action_toggle_send())
        self.root.bind_all("<Control-Shift-Return>", lambda e: self.action_queue_all_valid())
        self.root.bind_all("<Control-f>", lambda e: self.search_entry.focus_set() if hasattr(self, "search_entry") else None)
        self.root.bind_all("<Control-F>", lambda e: self.search_entry.focus_set() if hasattr(self, "search_entry") else None)
        self.root.bind_all("<F1>", lambda e: self.show_shortcuts_help())
        self.root.bind_all("<F2>", self._shortcut_rename)
        self.root.bind_all("<Delete>", self._shortcut_delete)
        self.root.bind_all("<BackSpace>", self._shortcut_delete)
        self.root.bind_all("<Return>", self._shortcut_enter)
        self.root.bind_all("<space>", self._shortcut_enter)
        self.root.bind_all("<Alt-Up>", lambda e: self._shortcut_move_queue(-1))
        self.root.bind_all("<Alt-Down>", lambda e: self._shortcut_move_queue(1))
        self.root.bind_all("<Control-Up>", lambda e: self._shortcut_move_queue(-1))
        self.root.bind_all("<Control-Down>", lambda e: self._shortcut_move_queue(1))
        self.root.bind_all("<Alt-Home>", lambda e: self._shortcut_move_queue(-9999))
        self.root.bind_all("<Alt-End>", lambda e: self._shortcut_move_queue(9999))
        self.root.bind_all("<Control-a>", self._shortcut_select_all)
        self.root.bind_all("<Control-A>", self._shortcut_select_all)

    def _shortcut_enter(self, _event=None):
        if hasattr(self, "search_entry") and self.root.focus_get() in (
            self.search_entry,
            getattr(self.search_entry, "_entry", None),
        ):
            return
        if self.last_focused_panel == "lib" and self.selected_lib_paths:
            for rec in self.store.get_visible_records():
                if LibraryStore._norm(rec["path"]) in self.selected_lib_paths:
                    self.add_record_to_queue(rec)

    def _shortcut_rename(self, _event=None):
        if self.selected_lib_paths:
            target = next(iter(self.selected_lib_paths))
            rec = self.store.records.get(target)
            if rec:
                self.action_rename_record(rec)

    def _shortcut_delete(self, _event=None):
        if hasattr(self, "search_entry") and self.root.focus_get() in (
            self.search_entry,
            getattr(self.search_entry, "_entry", None),
        ):
            return
        if self.last_focused_panel == "queue" and self.selected_queue_paths:
            for item in list(self.queue_items):
                if item["path"] in self.selected_queue_paths:
                    self.remove_from_queue(item)
        elif self.last_focused_panel == "lib" and self.selected_lib_paths:
            for norm_p in list(self.selected_lib_paths):
                rec = self.store.records.get(norm_p)
                if rec:
                    self.action_remove_record(rec)

    def _shortcut_move_queue(self, delta: int):
        if not self.selected_queue_paths:
            return
        target_path = next(iter(self.selected_queue_paths))
        for idx, item in enumerate(self.queue_items):
            if item["path"] == target_path:
                new_idx = 0 if delta < -100 else (len(self.queue_items) - 1 if delta > 100 else idx + delta)
                self.move_queue_item(idx, new_idx)
                break

    def _shortcut_select_all(self, _event=None):
        if self.last_focused_panel == "queue":
            self.selected_queue_paths = {x["path"] for x in self.queue_items}
            self.render_queue_rows()
        else:
            self.selected_lib_paths = {
                LibraryStore._norm(r["path"]) for r in self.store.get_visible_records(self.search_var.get())
            }
            self.render_library_rows()

    def show_shortcuts_help(self):
        dlg = ctk.CTkToplevel(self.root)
        dlg.title("Atalhos Rápidos (F1)")
        dlg.configure(fg_color=self.BG_CARD)
        dlg.geometry("540x410")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()

        ctk.CTkLabel(
            dlg,
            text="?  Atalhos Rápidos",
            font=("Segoe UI", 16, "bold"),
            text_color="#58a6ff",
        ).pack(pady=(18, 10))

        box = ctk.CTkFrame(
            dlg, fg_color=self.BG_MAIN, border_color=self.BDR, border_width=1, corner_radius=10
        )
        box.pack(fill="both", expand=True, padx=22, pady=(0, 14))

        help_txt = (
            "MOUSE:\n"
            "• Duplo clique em 'Jogos Disponíveis': Envia para a Fila\n"
            "• Duplo clique na 'Fila de Envio': Detalhes (se erro) ou remove\n"
            "• Arrastar linha na Fila: Muda a ordem de envio\n"
            "• Botão direito: Menu de ações rápido\n\n"
            "TECLADO:\n"
            "• Enter: Envia selecionados para a Fila\n"
            "• Ctrl + Shift + Enter: Envia todos os jogos válidos\n"
            "• F2: Renomear jogo   |   Del / Backspace: Remover\n"
            "• Alt + ↑ / ↓: Mover na Fila   |   Alt + Home / End: Topo / Fim\n"
            "• Ctrl + O: + PKG   |   Ctrl + D: + Pasta\n"
            "• F5 / Ctrl + R: Atualizar   |   F9 / Ctrl + Enter: Enviar / Parar\n"
            "• Ctrl + F: Busca rápida"
        )
        ctk.CTkLabel(
            box, text=help_txt, font=("Segoe UI", 12), text_color=self.TXT, justify="left", anchor="nw"
        ).pack(fill="both", expand=True, padx=16, pady=14)

        ctk.CTkButton(
            dlg,
            text="Fechar",
            font=("Segoe UI", 12, "bold"),
            fg_color=self.BLU_BTN,
            hover_color=self.BLU,
            text_color="#ffffff",
            corner_radius=8,
            height=34,
            cursor="hand2",
            command=dlg.destroy,
        ).pack(pady=(0, 16))

    def _on_ps4_combo_changed(self, choice: str = None):
        val = choice if choice is not None else self.ps4_combo.get()
        if val == self.tr("rescan_select") or "↻" in val:
            self.show_splash_and_scan()
            return
        if val == self.tr("manual_ip_select") or "⌨" in val:
            self._prompt_manual_ip_from_splash()
            return
        if hasattr(self, "ps4_values") and val in self.ps4_values:
            idx = self.ps4_values.index(val)
            if 0 <= idx < len(self.discovered_ps4s):
                self.active_ps4 = self.discovered_ps4s[idx]
                self._set_footer(f"PS4: {self.active_ps4['url']}")

    def _set_footer(self, msg: str):
        if not hasattr(self, "footer_lbl") or not self.footer_lbl.winfo_exists():
            return
        ps4_txt = (
            f"PS4: {self.active_ps4['url']}"
            if self.active_ps4
            else "Modo Offline"
        )
        keepalive_badge = "   |   ⚡ Anti-Repouso (10s)" if self.is_sending else ""
        local_ip = get_local_ip(
            self.active_ps4["ip"] if self.active_ps4 else DEFAULT_PS4_IP,
            self.active_ps4["port"] if self.active_ps4 else 12801,
        )
        link_mbps = get_nic_link_speed_mbps(local_ip)
        if link_mbps >= 1000:
            link_badge = f"   |   🔗 {link_mbps // 1000} Gbps"
        elif link_mbps > 0:
            link_badge = f"   |   ⚠ Link {link_mbps} Mbps"
        else:
            link_badge = ""
        self.footer_lbl.configure(
            text=f"● {ps4_txt}   |   HTTP PC: http://{local_ip}:{self.http_port}/{link_badge}{keepalive_badge}   |   {msg}"
        )

    # ------------------------------------------------------------------
    # Background Queue Transfer Engine (Preserves 100% of verified RPI logic)
    # ------------------------------------------------------------------
    def _verify_active_ps4_rpi(self) -> bool:
        """Verify in real time whether Remote Package Installer is running on the selected PS4."""
        if not self.active_ps4:
            return False
        ip = self.active_ps4["ip"]
        preferred_port = self.active_ps4.get("port", 12801)
        ports_to_check = [preferred_port] + [p for p in RPI_PORTS if p != preferred_port]
        for port in ports_to_check:
            res = probe_ps4_endpoint(ip, port, tcp_timeout=1.0)
            if res:
                self.active_ps4 = res
                return True
        return False

    def action_toggle_send(self):
        if self.is_sending:
            self.stop_requested = True
            self._set_footer("Solicitando parada após o ciclo atual...")
            return

        if not self.active_ps4 or not self._verify_active_ps4_rpi():
            self.sound.play("error")
            messagebox.showwarning(
                self.tr("rpi_not_running_title"),
                self.tr("rpi_not_running_msg"),
                parent=self.root,
            )
            self._set_footer(self.tr("rpi_not_running_title"))
            return

        pending = [x for x in self.queue_items if x["status"] == "pendente"]
        if not pending:
            self.sound.play("error")
            messagebox.showinfo(
                "Fila sem itens pendentes",
                "Adicione jogos à Fila de Envio (ou clique em 🔄 nos itens com erro) antes de iniciar.",
                parent=self.root,
            )
            return

        self.is_sending = True
        self.stop_requested = False
        self.sound.play("send_start")
        self.send_btn.configure(text=self.tr("stop_send"), fg_color=self.RED, hover_color=self.RED_HOV)
        self.worker_thread = threading.Thread(target=self._queue_worker_loop, daemon=True)
        self.worker_thread.start()
        self.keepalive_thread = threading.Thread(target=self._keepalive_loop, daemon=True)
        self.keepalive_thread.start()

    def _keepalive_loop(self):
        """Send a wake/heartbeat pulse every 10s while sending packages to prevent PS4 rest/idle."""
        ddp_packet = (
            b"SRCH * HTTP/1.1\r\n"
            b"device-discovery-protocol-version:00020020\r\n\r\n"
        )
        while self.is_sending and not self.stop_requested:
            ps4 = self.active_ps4
            if ps4:
                ip = ps4["ip"]
                url = ps4["url"]
                # 1. Pulso UDP na porta 987 (PS4 Device Discovery / Standby Wake Protocol)
                try:
                    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp_sock:
                        udp_sock.settimeout(1.0)
                        udp_sock.sendto(ddp_packet, (ip, 987))
                except OSError:
                    pass
                # 2. Pulso HTTP GET / na porta do Remote PKG Installer (12801/12800)
                try:
                    req = urllib.request.Request(f"{url}/", method="GET")
                    with urllib.request.urlopen(req, timeout=2.5) as resp:
                        resp.read(256)
                except Exception:
                    pass
            for _ in range(10):
                if not self.is_sending or self.stop_requested:
                    return
                time.sleep(1.0)

    def _register_aliases_for_item(self, item: dict, item_idx: int, local_ip: str) -> list:
        """Map space-free URLs (/pkg_<idx>_<part>.pkg) in memory for all parts of item."""
        urls = []
        parts = item.get("parts") or [item["path"]]
        with STATE_LOCK:
            self.stream_stats[item["path"]] = 0
            for p_idx, part_path in enumerate(parts):
                alias = f"/pkg_{item_idx}_{p_idx}.pkg" if len(parts) > 1 else f"/pkg_{item_idx}.pkg"
                entry = {"path": part_path, "alias": alias, "stat_key": item["path"]}
                self.alias_map[alias] = entry
                self.name_map[os.path.basename(part_path)] = entry
                urls.append(f"http://{local_ip}:{self.http_port}{alias}")
        return urls

    def _queue_worker_loop(self):
        ps4_url = self.active_ps4["url"]
        ps4_ip = self.active_ps4["ip"]
        ps4_port = self.active_ps4["port"]
        local_ip = get_local_ip(ps4_ip, ps4_port)

        idx = 0
        while idx < len(self.queue_items) and not self.stop_requested:
            item = self.queue_items[idx]
            if item["status"] != "pendente":
                idx += 1
                continue

            ok = self._transfer_single_queue_item(item, idx, ps4_url, local_ip)
            self.root.after(0, self.render_queue_rows)

            has_more_pending = any(x["status"] == "pendente" for x in self.queue_items[idx + 1 :])
            if ok and has_more_pending and not self.stop_requested:
                for rem in range(WAIT_BETWEEN_PKGS_SEC, 0, -1):
                    if self.stop_requested:
                        break
                    self.root.after(
                        0,
                        lambda r=rem: self._set_footer(
                            f"Aguardando {r}s antes de iniciar o próximo pacote..."
                        ),
                    )
                    time.sleep(1)
            idx += 1

        self.is_sending = False
        self.stop_requested = False
        self.root.after(0, self._on_queue_worker_finished)

    def _on_queue_worker_finished(self):
        if hasattr(self, "send_btn") and self.send_btn.winfo_exists():
            self.send_btn.configure(
                text=self.tr("send_games"), fg_color=self.GRN, hover_color=self.GRN_HOV
            )
        done = sum(1 for x in self.queue_items if x["status"] == "concluido")
        errs = sum(1 for x in self.queue_items if x["status"] == "erro")
        if done > 0 and errs == 0:
            self.sound.play("queue_complete")
        elif errs > 0:
            self.sound.play("error")
        self.render_queue_rows()
        self._set_footer(f"Fila finalizada! Concluídos: {done} | Erros: {errs}")

    def _transfer_single_queue_item(self, item: dict, item_idx: int, ps4_url: str, local_ip: str) -> bool:
        parts = item.get("parts") or [item["path"]]
        if not all(os.path.isfile(p) for p in parts):
            item["status"] = "erro"
            item["error_code"] = "MISSING_FILE"
            item["error_msg"] = "Arquivo ausente no disco"
            return False

        total_size = sum(os.path.getsize(p) for p in parts)
        item["size"] = total_size
        if total_size <= 0:
            item["status"] = "erro"
            item["error_code"] = "0_BYTES"
            item["error_msg"] = "Arquivo vazio (0 bytes)"
            return False

        meta = parse_pkg_metadata(parts[0])
        if not meta["valid_magic"]:
            item["status"] = "erro"
            item["error_code"] = "INVALID_PKG"
            item["error_msg"] = "Cabecalho PKG invalido"
            return False

        item["status"] = "enviando"
        item["progress"] = 0
        item["speed_text"] = "Iniciando..."
        self.root.after(0, self.render_queue_rows)
        self.root.after(
            0,
            lambda: self._set_footer(f"Enviando '{item['display_name']}' ({format_size(total_size)})..."),
        )

        # Pre-check opcional via /api/is_exists para jogos base com Title ID conhecido
        if item.get("title_id") and item.get("pkg_type") == "Jogo":
            try:
                chk = post_json_ps4(ps4_url, "/api/is_exists", {"title_id": item["title_id"]}, timeout=5)
                if str(chk.get("exists", "")).lower() == "true":
                    item["status"] = "erro"
                    item["error_code"] = "80990088"
                    item["error_msg"] = "Jogo ja instalado no PS4 (80990088)"
                    item["speed_text"] = "Já instalado"
                    return False
            except Exception:
                pass

        pkg_urls = self._register_aliases_for_item(item, item_idx, local_ip)

        try:
            resp = post_json_ps4(ps4_url, "/api/install", {"type": "direct", "packages": pkg_urls}, timeout=15)
        except Exception as exc:
            item["status"] = "erro"
            item["error_code"] = "NETWORK_ERR"
            item["error_msg"] = str(exc)
            item["speed_text"] = "Falha"
            return False

        if resp.get("status") == "fail":
            err_hex = str(resp.get("error_code_hex") or resp.get("error_code") or "")
            err_txt = str(resp.get("error") or err_hex or "Falha no PS4")
            item["status"] = "erro"
            item["error_code"] = err_hex or err_txt
            item["error_msg"] = err_txt
            item["speed_text"] = "Recusado"
            return False

        task_id = resp.get("task_id")
        if task_id is None or (isinstance(task_id, int) and task_id < 0):
            if resp.get("status") == "success":
                item["status"] = "erro"
                item["error_code"] = "80990088"
                item["error_msg"] = "Jogo ja instalado ou interrompido (80990088)"
                item["speed_text"] = "Já instalado"
                return False
            item["status"] = "erro"
            item["error_code"] = "NO_TASK_ID"
            item["error_msg"] = "Resposta sem task_id do PS4"
            return False

        poll_failures = 0
        last_bytes = 0
        last_time = time.time()

        while not self.stop_requested:
            time.sleep(1.0)
            now = time.time()
            dt = max(0.1, now - last_time)

            try:
                prog = post_json_ps4(ps4_url, "/api/get_task_progress", {"task_id": task_id}, timeout=10)
            except Exception as exc:
                poll_failures += 1
                if poll_failures >= 5:
                    item["status"] = "erro"
                    item["error_code"] = "TIMEOUT"
                    item["error_msg"] = str(exc)
                    item["speed_text"] = "Sem resposta"
                    return False
                continue

            if prog.get("status") != "success":
                poll_failures += 1
                if poll_failures >= 5:
                    item["status"] = "erro"
                    item["error_code"] = "TASK_LOST"
                    item["error_msg"] = f"Tarefa #{task_id} perdida no PS4"
                    return False
                continue

            poll_failures = 0

            if prog.get("error"):
                err_val = prog.get("error")
                try:
                    err_hex = f"{int(err_val) & 0xFFFFFFFF:08X}"
                except (TypeError, ValueError):
                    err_hex = str(err_val)
                item["status"] = "erro"
                item["error_code"] = err_hex
                item["error_msg"] = f"Erro PS4 0x{err_hex}"
                item["speed_text"] = "Erro"
                return False

            with STATE_LOCK:
                streamed = self.stream_stats.get(item["path"], 0)

            rpi_trans = int(prog.get("transferred_bytes") or prog.get("transferred_total") or 0)
            cur_bytes = max(rpi_trans, streamed)
            speed_bps = max(0.0, (cur_bytes - last_bytes) / dt)
            last_bytes = cur_bytes
            last_time = now

            pct = int(prog.get("progress_percent") or 0)
            if pct == 0 and total_size > 0 and cur_bytes > 0:
                pct = min(99, int((cur_bytes / total_size) * 100))

            item["progress"] = max(0, min(100, pct))
            item["speed_text"] = format_speed(speed_bps)

            if item["progress"] >= 100:
                item["progress"] = 100
                item["status"] = "concluido"
                item["speed_text"] = "100% OK"
                self.sound.play("pkg_done")
                return True

            self.root.after(0, self.render_queue_rows)

        return False

    def on_close(self):
        if self.is_sending:
            if not messagebox.askyesno(
                "Envio em andamento",
                "Há uma transferência ativa para o PS4. Se fechar agora, o download no PS4 será interrompido.\n\n"
                "Deseja realmente sair?",
                parent=self.root,
            ):
                return
        self.stop_requested = True
        self.spinner_running = False
        try:
            self.httpd.shutdown()
            self.httpd.server_close()
        except Exception:
            pass
        self.root.destroy()


def main():
    if getattr(sys, "frozen", False):
        base_dir = os.path.dirname(os.path.abspath(sys.executable))
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    root = ctk.CTk()
    Ps4PkgSenderGUI(root, base_dir)
    root.mainloop()


if __name__ == "__main__":
    main()
