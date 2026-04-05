from django.core.management.base import BaseCommand
import json
import uuid
import os

class Command(BaseCommand):
    help = 'Genera un reto personalizado para el alumno'

    def add_arguments(self, parser):
        parser.add_argument('--alumno', type=str, help='Nombre del alumno')
        parser.add_argument('--codigo', type=str, help='Codigo de alumno')

    def handle(self, *args, **options):
        alumno = options['alumno']
        codigo = options['codigo']
        if not alumno or not codigo:
            self.stdout.write(self.style.ERROR('Error: Debes proveer --alumno y --codigo'))
            return
            
        token = str(uuid.uuid4())[:8].upper()
        
        datos = {
            "alumno": alumno,
            "codigo": codigo,
            "token": token,
            "mensaje": "Reto activado para SENATI. Procede con los bloques de la lista."
        }
        
        os.makedirs('retos', exist_ok=True)
        nombre_archivo = f"retos/{alumno.replace(' ', '_')}-{codigo}.json"
        
        with open(nombre_archivo, 'w') as f:
            json.dump(datos, f, indent=4)
            
        self.stdout.write(self.style.SUCCESS(f'¡Archivo creado! Token: {token}'))
        self.stdout.write(self.style.SUCCESS(f'Ruta: {nombre_archivo}'))
