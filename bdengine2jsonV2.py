import json
import math
import os
import gzip
import glob

def extract_transform(m):
    """
    puto programa de mierda me costo un huevo
    si ves esto  sofi no se, avisame si ves un problema o falla
    """
    EPS = 1e-10
    m = [0.0 if abs(x) < EPS else x for x in m]

    tx, ty, tz = m[3], m[7], m[11]

    # Ejes del bloque en MC (columnas de la sub-matriz)
    ex = [m[0], m[4], m[8]]
    ey = [m[1], m[5], m[9]]
    ez = [m[2], m[6], m[10]]

    # Transformar las 8 esquinas del cubo [0,0,0]-[1,1,1] a espacio BB
    corners = []
    for cx in [0, 1]:
        for cy in [0, 1]:
            for cz in [0, 1]:
                wx = tx + cx*ex[0] + cy*ey[0] + cz*ez[0]
                wy = ty + cx*ex[1] + cy*ey[1] + cz*ez[1]
                wz = tz + cx*ex[2] + cy*ey[2] + cz*ez[2]
                # Espejo Z + escala *16
                corners.append((wx * 16, wy * 16, -wz * 16))

    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    zs = [c[2] for c in corners]

    origin = [min(xs), min(ys), min(zs)]
    size   = [max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)]

    # Sin rotación - el espejo Z + bounding box ya captura la orientación correcta
    rot = [0.0, 0.0, 0.0]

    return origin, size, rot


def convert_bdengine_to_bb(input_path, output_path):
    print(f"🔍 Leyendo: {input_path}...")

    if not os.path.exists(input_path):
        print(f"Error: No se encontró '{input_path}'.")
        return

    raw_data = None
    try:
        with gzip.open(input_path, 'rb') as f:
            raw_data = f.read()
    except OSError:
        with open(input_path, 'rb') as f:
            raw_data = f.read()

    content = raw_data.decode('utf-8', errors='ignore')

    start_index = content.find('[{"isCollection":')
    if start_index == -1:
        start_index = content.find('[{"')
    if start_index == -1:
        print("No se encontraron datos válidos.")
        return

    clean_json_str = content[start_index:]
    end_index = clean_json_str.rfind(']')
    if end_index != -1:
        clean_json_str = clean_json_str[:end_index + 1]

    try:
        data = json.loads(clean_json_str)
    except json.JSONDecodeError as e:
        print(f"Error al decodificar el JSON: {e}")
        return

    bb_model = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.converted",
                "texture_width": 64,
                "texture_height": 64
            },
            "bones": [{"name": "root", "pivot": [0, 0, 0]}]
        }]
    }

    blocks_data = []

    def search_blocks(node):
        if node.get("isBlockDisplay"):
            tm = node.get("transforms", [])
            if len(tm) >= 16:
                blocks_data.append((node, tm))
        for child in node.get("children", []):
            search_blocks(child)

    if isinstance(data, list):
        for node in data:
            search_blocks(node)
    else:
        search_blocks(data)

    count = 0
    for node, m in blocks_data:
        count += 1
        origin, size, rot = extract_transform(m)

        safe_name = str(node.get("name", "obj")).replace(":", "_").replace(" ", "_")
        bone_name = f"b_{count}_{safe_name}"

        pivot = [
            origin[0] + size[0] / 2,
            origin[1] + size[1] / 2,
            origin[2] + size[2] / 2
        ]

        bone = {
            "name": bone_name,
            "parent": "root",
            "pivot": pivot,
            "rotation": rot,
            "cubes": [{
                "origin": origin,
                "size": [max(0.01, s) for s in size],
                "uv": [0, 0]
            }]
        }
        bb_model["minecraft:geometry"][0]["bones"].append(bone)

    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(bb_model, f, indent=4)
        print(f"¡Siiii, finalizó la conversión de {input_path}! {count} bloques convertidos.\n")
    except Exception as e:
        print(f"Error al guardar: {e}")


if __name__ == "__main__":
    # Agarra todos los archivos que terminen en .bdengine en la carpeta actual
    archivos_bdengine = glob.glob("*.bdengine")
    
    if not archivos_bdengine:
        print("No hay archivos BDengine en esta carpeta.")
    else:
        print(f"¡Encontré {len(archivos_bdengine)} archivos! Arrancando la conversión...\n")
        for archivo in archivos_bdengine:
            # Separa el nombre del archivo de la extensión
            nombre_base = os.path.splitext(archivo)[0]
            archivo_salida = f"{nombre_base}.json"
            
            # Llama a la función con el archivo de entrada y el nuevo nombre .json
            convert_bdengine_to_bb(archivo, archivo_salida)
        
        print("Archivos listos!")