#!/usr/bin/env python3
"""
Zeeland Snelheidsmonitor - Maandelijkse data-analyse tool
© 2026 Henk van Ess - www.digitaldigging.org

Haalt maandelijks nieuwe snelheidsdata op van NDW/Zeeland en
meldt significante veranderingen voor journalistiek gebruik.
"""

import json
import csv
import os
import smtplib
import sqlite3
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from urllib.request import urlopen, Request
from collections import defaultdict

# === CONFIGURATIE ===
CONFIG = {
    # WFS endpoint
    'wfs_url': 'https://opengeodata.zeeland.nl/geoserver/Verkeer/wfs?service=WFS&version=2.0.0&request=GetFeature&typeName=Verkeer:geocst_vrktelv85vln&outputFormat=application/json',

    # Drempelwaarden voor alerts
    'alert_nieuwe_overschrijding': 10,  # km/h boven limiet voor nieuwe alert
    'alert_stijging': 3,                 # km/h stijging t.o.v. vorige meting
    'alert_daling': 5,                   # km/h daling (positief nieuws)

    # Email instellingen (vul in voor email functie)
    'email_enabled': False,
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587,
    'smtp_user': '',          # Vul in: je email
    'smtp_password': '',      # Vul in: app-wachtwoord
    'email_to': '',           # Vul in: ontvanger
    'email_from': '',         # Vul in: afzender

    # Export locatie
    'export_dir': os.path.dirname(os.path.abspath(__file__)),
    'database': os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snelheid_history.db'),
}


def init_database():
    """Maak database voor historische data."""
    conn = sqlite3.connect(CONFIG['database'])
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS metingen (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ophaal_datum TEXT,
            locatie_id TEXT,
            wegnr TEXT,
            straatnaam TEXT,
            woonplaats TEXT,
            limiet INTEGER,
            v85 REAL,
            v90 REAL,
            gem_snelheid REAL,
            intensiteit INTEGER,
            meet_datum TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            datum TEXT,
            type TEXT,
            locatie_id TEXT,
            wegnr TEXT,
            beschrijving TEXT,
            oude_waarde REAL,
            nieuwe_waarde REAL
        )
    ''')
    conn.commit()
    return conn


def fetch_data():
    """Haal actuele data op van WFS service."""
    print("📡 Data ophalen van NDW/Zeeland...")

    try:
        # SSL context voor macOS compatibiliteit
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        req = Request(CONFIG['wfs_url'], headers={'User-Agent': 'SnelheidsMonitor/1.0'})
        response = urlopen(req, timeout=60, context=ctx)
        data = json.loads(response.read().decode('utf-8'))
        print(f"   ✓ {len(data['features'])} records opgehaald")
        return data
    except Exception as e:
        print(f"   ✗ Fout bij ophalen: {e}")
        return None


def parse_data(raw_data):
    """Parse ruwe data naar bruikbaar formaat."""
    locaties = defaultdict(list)

    for f in raw_data['features']:
        p = f['properties']
        locatie_id = p.get('id') or f"{p.get('wegnr')} hm:{p.get('hm')}"
        locaties[locatie_id].append(p)

    # Meest recente per locatie
    resultaat = []
    for loc_id, metingen in locaties.items():
        metingen_sorted = sorted(metingen, key=lambda x: x.get('datum') or '', reverse=True)
        laatste = metingen_sorted[0]

        try:
            limiet = int(float(laatste.get('max_snelheid', 0)))
        except:
            continue

        if limiet == 0:
            continue

        v85 = laatste.get('v85')
        if v85 is None:
            continue

        resultaat.append({
            'locatie_id': loc_id,
            'wegnr': laatste.get('wegnr'),
            'straatnaam': laatste.get('straatnaam') or '',
            'woonplaats': laatste.get('woonplaats') or '',
            'limiet': limiet,
            'v85': v85,
            'v90': laatste.get('v90'),
            'gem_snelheid': laatste.get('gemiddelde_snelheid'),
            'intensiteit': laatste.get('intensiteit') or 0,
            'meet_datum': (laatste.get('datum') or '')[:10],
            'overschrijding': v85 - limiet
        })

    return resultaat


def get_vorige_meting(conn, locatie_id):
    """Haal vorige meting op uit database."""
    c = conn.cursor()
    c.execute('''
        SELECT v85, limiet, ophaal_datum FROM metingen
        WHERE locatie_id = ?
        ORDER BY ophaal_datum DESC
        LIMIT 1
    ''', (locatie_id,))
    row = c.fetchone()
    return {'v85': row[0], 'limiet': row[1], 'datum': row[2]} if row else None


def save_meting(conn, meting, ophaal_datum):
    """Sla meting op in database."""
    c = conn.cursor()
    c.execute('''
        INSERT INTO metingen (ophaal_datum, locatie_id, wegnr, straatnaam, woonplaats,
                              limiet, v85, v90, gem_snelheid, intensiteit, meet_datum)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        ophaal_datum,
        meting['locatie_id'],
        meting['wegnr'],
        meting['straatnaam'],
        meting['woonplaats'],
        meting['limiet'],
        meting['v85'],
        meting['v90'],
        meting['gem_snelheid'],
        meting['intensiteit'],
        meting['meet_datum']
    ))
    conn.commit()


def save_alert(conn, alert):
    """Sla alert op in database."""
    c = conn.cursor()
    c.execute('''
        INSERT INTO alerts (datum, type, locatie_id, wegnr, beschrijving, oude_waarde, nieuwe_waarde)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        alert['datum'],
        alert['type'],
        alert['locatie_id'],
        alert['wegnr'],
        alert['beschrijving'],
        alert.get('oude_waarde'),
        alert['nieuwe_waarde']
    ))
    conn.commit()


def analyse_veranderingen(conn, metingen, ophaal_datum):
    """Analyseer veranderingen t.o.v. vorige metingen."""
    alerts = []

    for m in metingen:
        vorige = get_vorige_meting(conn, m['locatie_id'])

        if vorige is None:
            # Nieuwe locatie met hoge overschrijding
            if m['overschrijding'] >= CONFIG['alert_nieuwe_overschrijding']:
                alerts.append({
                    'datum': ophaal_datum,
                    'type': 'NIEUWE_PROBLEEMWEG',
                    'locatie_id': m['locatie_id'],
                    'wegnr': m['wegnr'],
                    'beschrijving': f"Nieuwe meting {m['wegnr']} {m['straatnaam']}, {m['woonplaats']}: V85={m['v85']} km/h (limiet {m['limiet']}, +{m['overschrijding']:.0f} km/h)",
                    'nieuwe_waarde': m['v85']
                })
        else:
            # Bestaande locatie - check veranderingen
            verschil = m['v85'] - vorige['v85']

            if verschil >= CONFIG['alert_stijging']:
                alerts.append({
                    'datum': ophaal_datum,
                    'type': 'STIJGING',
                    'locatie_id': m['locatie_id'],
                    'wegnr': m['wegnr'],
                    'beschrijving': f"⚠️ STIJGING {m['wegnr']} {m['straatnaam']}, {m['woonplaats']}: V85 steeg van {vorige['v85']:.0f} naar {m['v85']:.0f} km/h (+{verschil:.1f})",
                    'oude_waarde': vorige['v85'],
                    'nieuwe_waarde': m['v85']
                })

            elif verschil <= -CONFIG['alert_daling']:
                alerts.append({
                    'datum': ophaal_datum,
                    'type': 'DALING',
                    'locatie_id': m['locatie_id'],
                    'wegnr': m['wegnr'],
                    'beschrijving': f"✓ VERBETERING {m['wegnr']} {m['straatnaam']}, {m['woonplaats']}: V85 daalde van {vorige['v85']:.0f} naar {m['v85']:.0f} km/h ({verschil:.1f})",
                    'oude_waarde': vorige['v85'],
                    'nieuwe_waarde': m['v85']
                })

    return alerts


def genereer_rapport(metingen, alerts, ophaal_datum):
    """Genereer journalistiek rapport."""

    # Sorteer op overschrijding
    top10 = sorted(metingen, key=lambda x: x['overschrijding'], reverse=True)[:10]

    # Statistieken
    totaal = len(metingen)
    boven_limiet = len([m for m in metingen if m['overschrijding'] > 0])
    pct_boven = (boven_limiet / totaal * 100) if totaal > 0 else 0
    gem_overschrijding = sum(m['overschrijding'] for m in metingen) / totaal if totaal > 0 else 0

    rapport = f"""
================================================================================
SNELHEIDSMONITOR ZEELAND - MAANDRAPPORT
Datum: {ophaal_datum}
© 2026 Henk van Ess - www.digitaldigging.org
================================================================================

SAMENVATTING
------------
Meetpunten geanalyseerd: {totaal}
Meetpunten met V85 > limiet: {boven_limiet} ({pct_boven:.0f}%)
Gemiddelde overschrijding: {gem_overschrijding:+.1f} km/h

"""

    if alerts:
        rapport += f"""
================================================================================
⚡ ALERTS ({len(alerts)})
================================================================================
"""
        stijgingen = [a for a in alerts if a['type'] == 'STIJGING']
        dalingen = [a for a in alerts if a['type'] == 'DALING']
        nieuwe = [a for a in alerts if a['type'] == 'NIEUWE_PROBLEEMWEG']

        if stijgingen:
            rapport += "\n🔴 STIJGINGEN (potentieel nieuwswaardig):\n"
            for a in stijgingen:
                rapport += f"   • {a['beschrijving']}\n"

        if nieuwe:
            rapport += "\n🟡 NIEUWE PROBLEEMWEGEN:\n"
            for a in nieuwe:
                rapport += f"   • {a['beschrijving']}\n"

        if dalingen:
            rapport += "\n🟢 VERBETERINGEN:\n"
            for a in dalingen:
                rapport += f"   • {a['beschrijving']}\n"
    else:
        rapport += "\n✓ Geen significante veranderingen t.o.v. vorige meting.\n"

    rapport += f"""
================================================================================
TOP 10 HARDRIJDERSWEGEN
================================================================================
{"Rang":<5} {"Weg":<8} {"Locatie":<35} {"Limiet":<8} {"V85":<8} {"+km/h":<8}
{"-"*80}
"""

    for i, m in enumerate(top10, 1):
        locatie = f"{m['straatnaam']}, {m['woonplaats']}"[:35]
        rapport += f"{i:<5} {m['wegnr']:<8} {locatie:<35} {m['limiet']:<8} {m['v85']:<8.0f} +{m['overschrijding']:<7.0f}\n"

    rapport += f"""
================================================================================
BRONVERMELDING
================================================================================
Data: NDW (Nederlandse Databank Wegverkeer) via Dataportaal Zeeland
URL: https://dataportaal.zeeland.nl
Licentie: CC0 1.0 - vrij te gebruiken

Gegenereerd door: Snelheidsmonitor Zeeland
================================================================================
"""

    return rapport


def export_rapport(rapport, ophaal_datum):
    """Exporteer rapport naar bestand."""
    filename = f"snelheid_rapport_{ophaal_datum}.txt"
    filepath = os.path.join(CONFIG['export_dir'], filename)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(rapport)

    print(f"   ✓ Rapport geëxporteerd: {filepath}")
    return filepath


def export_csv(metingen, ophaal_datum):
    """Exporteer data naar CSV."""
    filename = f"snelheid_data_{ophaal_datum}.csv"
    filepath = os.path.join(CONFIG['export_dir'], filename)

    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'wegnr', 'straatnaam', 'woonplaats', 'limiet', 'v85', 'v90',
            'gem_snelheid', 'overschrijding', 'intensiteit', 'meet_datum'
        ])
        writer.writeheader()
        for m in sorted(metingen, key=lambda x: x['overschrijding'], reverse=True):
            writer.writerow({
                'wegnr': m['wegnr'],
                'straatnaam': m['straatnaam'],
                'woonplaats': m['woonplaats'],
                'limiet': m['limiet'],
                'v85': m['v85'],
                'v90': m['v90'],
                'gem_snelheid': m['gem_snelheid'],
                'overschrijding': round(m['overschrijding'], 1),
                'intensiteit': m['intensiteit'],
                'meet_datum': m['meet_datum']
            })

    print(f"   ✓ CSV geëxporteerd: {filepath}")
    return filepath


def send_email(rapport, alerts, ophaal_datum):
    """Verstuur rapport via email."""
    if not CONFIG['email_enabled']:
        print("   ⊘ Email uitgeschakeld in configuratie")
        return False

    if not CONFIG['smtp_user'] or not CONFIG['email_to']:
        print("   ⊘ Email niet geconfigureerd")
        return False

    try:
        msg = MIMEMultipart()
        msg['From'] = CONFIG['email_from']
        msg['To'] = CONFIG['email_to']

        # Onderwerp met alert-indicator
        if any(a['type'] == 'STIJGING' for a in alerts):
            msg['Subject'] = f"⚠️ SNELHEIDSMONITOR ZEELAND - Stijgingen gedetecteerd ({ophaal_datum})"
        else:
            msg['Subject'] = f"Snelheidsmonitor Zeeland - Maandrapport ({ophaal_datum})"

        msg.attach(MIMEText(rapport, 'plain', 'utf-8'))

        server = smtplib.SMTP(CONFIG['smtp_server'], CONFIG['smtp_port'])
        server.starttls()
        server.login(CONFIG['smtp_user'], CONFIG['smtp_password'])
        server.send_message(msg)
        server.quit()

        print(f"   ✓ Email verstuurd naar {CONFIG['email_to']}")
        return True

    except Exception as e:
        print(f"   ✗ Email fout: {e}")
        return False


def run_monitor():
    """Hoofdfunctie - voer monitoring uit."""
    print("\n" + "="*60)
    print("SNELHEIDSMONITOR ZEELAND")
    print("© 2026 Henk van Ess - www.digitaldigging.org")
    print("="*60 + "\n")

    ophaal_datum = datetime.now().strftime('%Y-%m-%d')

    # 1. Database initialiseren
    print("📁 Database initialiseren...")
    conn = init_database()
    print("   ✓ Database gereed")

    # 2. Data ophalen
    raw_data = fetch_data()
    if not raw_data:
        print("\n✗ Kon geen data ophalen. Gestopt.")
        return

    # 3. Data parsen
    print("🔍 Data analyseren...")
    metingen = parse_data(raw_data)
    print(f"   ✓ {len(metingen)} meetpunten verwerkt")

    # 4. Veranderingen analyseren
    print("📊 Veranderingen detecteren...")
    alerts = analyse_veranderingen(conn, metingen, ophaal_datum)
    print(f"   ✓ {len(alerts)} alerts gegenereerd")

    # 5. Data opslaan
    print("💾 Data opslaan...")
    for m in metingen:
        save_meting(conn, m, ophaal_datum)
    for a in alerts:
        save_alert(conn, a)
    print("   ✓ Data opgeslagen in database")

    # 6. Rapport genereren
    print("📝 Rapport genereren...")
    rapport = genereer_rapport(metingen, alerts, ophaal_datum)

    # 7. Exporteren
    print("📤 Exporteren...")
    export_rapport(rapport, ophaal_datum)
    export_csv(metingen, ophaal_datum)

    # 8. Email versturen (optioneel)
    print("📧 Email...")
    send_email(rapport, alerts, ophaal_datum)

    # 9. Rapport tonen
    print("\n" + rapport)

    conn.close()
    print("\n✓ Monitoring voltooid!\n")


if __name__ == '__main__':
    run_monitor()
