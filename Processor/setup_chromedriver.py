#!/usr/bin/env python3
"""
Script para instalar ChromeDriver automáticamente
"""

import os
import sys
import subprocess
import platform

def install_chromedriver():
    """Instala ChromeDriver usando diferentes métodos según el sistema"""
    
    system = platform.system().lower()
    print(f"🔍 Sistema detectado: {system}")
    
    if system == "darwin":  # macOS
        print("🍎 Instalando ChromeDriver en macOS...")
        try:
            # Intentar con Homebrew
            result = subprocess.run(["brew", "--version"], capture_output=True, text=True)
            if result.returncode == 0:
                print("🍺 Homebrew detectado, instalando ChromeDriver...")
                subprocess.run(["brew", "install", "chromedriver"], check=True)
                print("✅ ChromeDriver instalado con Homebrew")
                return True
            else:
                print("❌ Homebrew no encontrado")
                
        except subprocess.CalledProcessError as e:
            print(f"❌ Error instalando con Homebrew: {e}")
        except FileNotFoundError:
            print("❌ Homebrew no está instalado")
    
    # Intentar con webdriver-manager
    try:
        print("📦 Intentando instalar webdriver-manager...")
        subprocess.run([sys.executable, "-m", "pip", "install", "webdriver-manager"], check=True)
        print("✅ webdriver-manager instalado")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error instalando webdriver-manager: {e}")
    
    return False

def test_chromedriver():
    """Prueba si ChromeDriver funciona"""
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        
        # Intentar usar webdriver-manager
        try:
            from webdriver_manager.chrome import ChromeDriverManager
            from selenium.webdriver.chrome.service import Service
            
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            driver.quit()
            print("✅ ChromeDriver con webdriver-manager funciona")
            return True
            
        except ImportError:
            # Intentar con ChromeDriver del sistema
            driver = webdriver.Chrome(options=chrome_options)
            driver.quit()
            print("✅ ChromeDriver del sistema funciona")
            return True
            
    except Exception as e:
        print(f"❌ Error probando ChromeDriver: {e}")
        return False

def main():
    print("🚀 CONFIGURACIÓN DE CHROMEDRIVER")
    print("=" * 40)
    
    # Probar si ya funciona
    if test_chromedriver():
        print("✅ ChromeDriver ya está funcionando")
        return True
    
    # Intentar instalar
    if install_chromedriver():
        print("\n🧪 Probando instalación...")
        if test_chromedriver():
            print("🎉 ¡ChromeDriver instalado y funcionando!")
            return True
        else:
            print("❌ ChromeDriver instalado pero no funciona")
    
    print("\n💡 Instrucciones manuales:")
    print("   1. Descarga ChromeDriver de: https://chromedriver.chromium.org/")
    print("   2. Extrae el archivo y muévelo a /usr/local/bin/")
    print("   3. Dale permisos: chmod +x /usr/local/bin/chromedriver")
    
    return False

if __name__ == "__main__":
    main()