import csv
import json

def filter_corrientes_schools():
    results = []
    
    with open('padron_Escuelas.csv', 'r', encoding='utf-8') as file:
        csv_reader = csv.reader(file)
        
        # Skip header rows (first 13 lines based on file structure)
        for _ in range(13):
            next(csv_reader)
        
        for row in csv_reader:
            if len(row) > 0 and row[0] == 'Corrientes':
                school_data = {
                    'Jurisdiccion': row[0],
                    'Localidad': row[5],
                    'Nombre': row[8],
                    'Domicilio': row[9]
                }
                results.append(school_data)
    
    # Save to JSON file
    with open('escuelas_corrientes.json', 'w', encoding='utf-8') as json_file:
        json.dump(results, json_file, ensure_ascii=False, indent=2)
    
    print(f"Filtered {len(results)} schools from Corrientes jurisdiction")
    return results

if __name__ == "__main__":
    filter_corrientes_schools()