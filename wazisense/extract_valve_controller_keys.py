#!/usr/bin/env python3
"""
Script pour extraire les clés d'un contrôleur de vanne depuis un fichier de paramètres.

Usage:
    python3 extract_valve_controller_keys.py <fichier_params> <identifiant> <fichier_sortie>

Exemple:
    python3 extract_valve_controller_keys.py ../DeviceKeys/valve_controllers.txt ValveTest1 keys_output.h
"""

import sys
import os


def extract_keys(params_file, identifier, output_file):
    """
    Extrait les clés d'un contrôleur de vanne spécifique.
    
    Args:
        params_file: Chemin vers le fichier de paramètres
        identifier: Nom du contrôleur (ex: ValveTest1, ValveTest2, Toto)
        output_file: Chemin vers le fichier de sortie
    """
    
    if not os.path.exists(params_file):
        print(f"Erreur: Le fichier '{params_file}' n'existe pas.", file=sys.stderr)
        sys.exit(1)
    
    try:
        with open(params_file, 'r') as f:
            content = f.read()
    except Exception as e:
        print(f"Erreur lors de la lecture du fichier: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Rechercher l'identifiant suivi de ':'
    identifier_marker = f"{identifier}:"
    
    if identifier_marker not in content:
        print(f"Erreur: L'identifiant '{identifier}' n'a pas été trouvé dans le fichier.", file=sys.stderr)
        print(f"\nIdentifiants disponibles:", file=sys.stderr)
        
        # Lister les identifiants disponibles
        lines = content.split('\n')
        for line in lines:
            if line.strip().endswith(':') and not line.startswith('--'):
                print(f"  - {line.strip().rstrip(':')}", file=sys.stderr)
        
        sys.exit(1)
    
    # Trouver la section correspondant à l'identifiant
    start_marker = "-- to_include --"
    end_marker = "-- // --"
    
    # Découper le contenu pour trouver la section de l'identifiant
    sections = content.split(identifier_marker)
    
    if len(sections) < 2:
        print(f"Erreur: Impossible de trouver la section pour '{identifier}'.", file=sys.stderr)
        sys.exit(1)
    
    # Prendre la partie après l'identifiant
    section = sections[1]
    
    # Trouver le début et la fin du code à extraire
    if start_marker not in section:
        print(f"Erreur: Marqueur '{start_marker}' non trouvé pour '{identifier}'.", file=sys.stderr)
        sys.exit(1)
    
    if end_marker not in section:
        print(f"Erreur: Marqueur '{end_marker}' non trouvé pour '{identifier}'.", file=sys.stderr)
        sys.exit(1)
    
    # Extraire le code entre les marqueurs
    code_start = section.index(start_marker) + len(start_marker)
    code_end = section.index(end_marker)
    
    extracted_code = section[code_start:code_end].strip()
    
    if not extracted_code:
        print(f"Erreur: Aucun code trouvé entre les marqueurs pour '{identifier}'.", file=sys.stderr)
        sys.exit(1)
    
    # Extraire le DEUI si présent
    deui = None
    deui_section = sections[1].split(start_marker)[0]
    for line in deui_section.split('\n'):
        if 'DEUI:' in line:
            deui = line.split('DEUI:')[1].strip()
            break
    
    # Écrire dans le fichier de sortie
    try:
        with open(output_file, 'w') as f:
            f.write(f"// Clés extraites pour: {identifier}\n")
            if deui:
                f.write(f"// Device EUI: {deui}\n")
            f.write(f"// Généré automatiquement depuis: {os.path.basename(params_file)}\n")
            f.write("\n")
            f.write(extracted_code)
            f.write("\n")
        
        print(f"✓ Clés pour '{identifier}' extraites avec succès dans '{output_file}'")
        if deui:
            print(f"  Device EUI: {deui}")
        
    except Exception as e:
        print(f"Erreur lors de l'écriture du fichier de sortie: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    """Point d'entrée du script."""
    
    if len(sys.argv) != 4:
        print("Usage: python3 extract_valve_controller_keys.py <fichier_params> <identifiant> <fichier_sortie>")
        print("\nExemple:")
        print("  python3 extract_valve_controller_keys.py ../DeviceKeys/valve_controllers.txt ValveTest1 keys_output.h")
        sys.exit(1)
    
    params_file = sys.argv[1]
    identifier = sys.argv[2]
    output_file = sys.argv[3]
    
    extract_keys(params_file, identifier, output_file)


if __name__ == "__main__":
    main()
