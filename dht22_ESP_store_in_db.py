#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
A small example subscriber
"""
import paho.mqtt.client as paho
import mariadb
import re

def on_message(mosq, obj, msg):
    #print ("%-20s %d %s" % (msg.topic, msg.qos, msg.payload))
    payload = msg.payload.decode().split('|')
    #print (msg.payload.decode())

    # Muster für eine Kommazahl mit Punkt
    pattern = r'\d+\.\d+'
    try:
        # Versuch, die Werte in float zu konvertieren
        temp_match = re.search(pattern, payload[0])
        hum_match = re.search(pattern, payload[1])
        mac = payload[2].strip()
        if temp_match and hum_match:
            temp_as_float = float(temp_match.group())
            hum_as_float = float(hum_match.group())
            print (str(temp_as_float) + "°C " + str(hum_as_float) + "% " + mac)
    except ValueError:
        print("Die empfangenen Werte können nicht in float gewandelt werden.")
        return
    except IndexError:
        print("Fehler beim Zugriff auf Payload-Daten.")
        return
    except Exception as e:
        print(f"Ein unerwarteter Fehler ist aufgetreten: {e}")
        return
    
    insert_dht22_values_in_db(temp_as_float , hum_as_float, mac )
    #mosq.publish('pong', 'ack', 0)

def on_publish(mosq, obj, mid):
    pass

def insert_dht22_values_in_db(temp, hum, esp_mac):
    try:
        # Versuch, die Werte in float zu konvertieren
        temp = float(temp)
        hum = float(hum)
    except ValueError:
        print("Die empfangenen Werte können nicht in float gewandelt werden.")
        return
    
    try:
        # Verbindung zur Datenbank herstellen
        conn = mariadb.connect(
            host="localhost",
            port=3306,
            user="root",
            password="password",
            database="sh"
        )
        
        # Cursor erstellen
        cur = conn.cursor() 
        cur.execute("SELECT temperatur FROM dht22_values WHERE esp_mac LIKE ? ORDER BY id DESC LIMIT 1", (esp_mac,))
        result = cur.fetchone()
                
        if result is not None:
            last_temp = result[0]
            # Überprüfen, ob der Unterschied mindestens 0.2 beträgt
            if abs(temp - last_temp) >= 0.2:
                # SQL-Anweisung zum Einfügen der Werte
                sql = "INSERT INTO dht22_values (temperatur, luftfeuchte, esp_mac) VALUES (?, ?, ?)"
                cur.execute(sql, (temp, hum, esp_mac))
                conn.commit()
                print("Werte erfolgreich eingefügt.")
            else:
                print("Der Unterschied bei diesem Sensor (MAC-Adresse)zum letzten Temperaturwert ist weniger als 0.2. Keine Einfügung.")
        else:
            # Falls keine vorherigen Werte vorhanden sind, direkt einfügen
            sql = "INSERT INTO dht22_values (temperatur, luftfeuchte, esp_mac) VALUES (?, ?, ?)"
            cur.execute(sql, (temp, hum, esp_mac))
            conn.commit()
            print("Werte erfolgreich eingefügt, kein vorherigen Wert zu der MAC gefunden.")
    
    except mariadb.Error as e:
        print(f"Fehler beim Verbinden zur Datenbank: {e}")
    
    finally:
        # Verbindung schließen
        if conn:
            conn.close()




if __name__ == '__main__':
    client = paho.Client(paho.CallbackAPIVersion.VERSION2)
    client.on_message = on_message
    client.on_publish = on_publish

    #client.tls_set('root.ca', certfile='c1.crt', keyfile='c1.key')
    client.connect("127.0.0.1", 1883, 60)

    client.subscribe("DHT22", 0)
    #client.subscribe("adult/#", 0)

    while client.loop() == 0:
        pass

# vi: set fileencoding=utf-8 :
