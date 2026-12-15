import json
import os


class GeneradorReportes:
    COLORES_MAP = {
        "amarillo": "#FFF176",
        "yellow": "#FFF176",
        "rojo": "#8C2B32",
        "red": "#8C2B32",
        "azul": "#1E88E5",
        "blue": "#1E88E5",
        "verde": "#5D5C31",
        "green": "#5D5C31",
        "negro": "#000000",
        "black": "#000000",
        "blanco": "#FFFFFF",
        "white": "#FFFFFF",
        "naranja": "#FB8C00",
        "orange": "#FB8C00",
        "morado": "#8E24AA",
        "purple": "#8E24AA",
        "gris": "#BDBDBD",
        "gray": "#BDBDBD",
        "celeste": "#4FC3F7"
    }

    def __init__(self, carnet):
        self.carnet = str(carnet).strip()

    def _traducir_color(self, nombre_color, defecto):
        if not nombre_color:
            return defecto
        clave = nombre_color.strip().lower()
        return self.COLORES_MAP.get(clave, nombre_color)

    def generar_json_errores(self, errores, carpeta_salida="."):
        ruta = os.path.join(carpeta_salida, f"ERRORES_{self.carnet}.json")
        lista_json = [
            {
                "descripcion": f"[{err.categoria}] {err.descripcion}",
                "fila": err.fila,
                "columna": err.columna
            }
            for err in errores
        ]
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(lista_json, f, indent=4, ensure_ascii=False)
        return ruta

    def generar_html_resultados(self, tokens, errores, operaciones, estilo, carpeta_salida="."):
        ruta = os.path.join(carpeta_salida, f"RESULTADOS_{self.carnet}.html")

        titulo = estilo.get("Texto", "Resultado de operaciones")
        bg_nodo = self._traducir_color(estilo.get("Color-Fondo-Nodo"), "#FFF176")
        fg_nodo = self._traducir_color(estilo.get("Color-Fuente-Nodo"), "#000000")
        forma_nodo = estilo.get("Forma-Nodo", "Circulo").strip().lower()

        filas_tokens = ""
        for idx, tok in enumerate(tokens, start=1):
            filas_tokens += f"""
            <tr>
                <td class="col-num">{idx}</td>
                <td><code class="lexema-pill">{self._escapar_html(tok.lexema)}</code></td>
                <td><span class="badge-token">{tok.tipo}</span></td>
                <td class="col-num">{tok.fila}</td>
                <td class="col-num">{tok.columna}</td>
            </tr>"""
        if not filas_tokens:
            filas_tokens = '<tr><td colspan="5" class="empty-msg">No se reconocieron lexemas.</td></tr>'

        filas_errores = ""
        for idx, err in enumerate(errores, start=1):
            filas_errores += f"""
            <tr>
                <td class="col-num">{idx}</td>
                <td><span class="badge-error">{err.categoria}</span></td>
                <td><code class="lexema-pill">{self._escapar_html(err.lexema)}</code></td>
                <td>{self._escapar_html(err.descripcion)}</td>
                <td class="col-num">{err.fila}</td>
                <td class="col-num">{err.columna}</td>
            </tr>"""
        if not filas_errores:
            filas_errores = '<tr><td colspan="6" class="empty-msg">No se detectaron errores en el archivo analizado.</td></tr>'

        filas_ops = ""
        arboles_html = ""
        ops_exitosas = 0
        for op in operaciones:
            es_ok = op.estado == "Exitosa"
            if es_ok:
                ops_exitosas += 1
            clase_estado = "status-ok" if es_ok else "status-err"
            filas_ops += f"""
            <tr>
                <td class="col-num">{op.numero}</td>
                <td><strong>{op.operacion}</strong></td>
                <td>{self._escapar_html(op.operandos_str)}</td>
                <td class="col-res">{op.resultado_str}</td>
                <td><span class="{clase_estado}">{op.estado}</span></td>
            </tr>"""

            if op.arbol is not None:
                svg = self._renderizar_arbol_svg(op.arbol, bg_nodo, fg_nodo, forma_nodo)
                arboles_html += f"""
                <div class="tree-card">
                    <div class="tree-header">
                        <span class="tree-title">Operación #{op.numero} · {op.operacion}</span>
                        <span class="tree-result">Resultado: {op.resultado_str}</span>
                    </div>
                    <div class="tree-canvas">
                        {svg}
                    </div>
                </div>"""
        if not filas_ops:
            filas_ops = '<tr><td colspan="5" class="empty-msg">No se procesaron operaciones.</td></tr>'

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Resultados LSON - {self.carnet}</title>
    <style>
        :root {{
            --olive: #5D5C31;
            --burgundy: #8C2B32;
            --white: #FFFFFF;
            --black: #000000;
            --bg-page: #F7F6F2;
            --border-subtle: #E2E0D8;
        }}

        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}

        body {{
            font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif;
            background-color: var(--bg-page);
            color: var(--black);
            line-height: 1.5;
            padding-bottom: 48px;
        }}

        /* Encabezado Principal */
        .hero-header {{
            background-color: var(--burgundy);
            color: var(--white);
            padding: 36px 40px;
            border-bottom: 5px solid var(--black);
        }}

        .hero-inner {{
            max-width: 1200px;
            margin: 0 auto;
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            flex-wrap: wrap;
            gap: 16px;
        }}

        .hero-tag {{
            display: inline-block;
            background-color: var(--black);
            color: var(--white);
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 1.5px;
            text-transform: uppercase;
            padding: 4px 10px;
            margin-bottom: 10px;
        }}

        .hero-header h1 {{
            font-size: 28px;
            font-weight: 700;
            letter-spacing: -0.3px;
        }}

        .hero-meta {{
            font-size: 14px;
            background-color: rgba(0, 0, 0, 0.25);
            padding: 8px 16px;
            border: 1px solid rgba(255, 255, 255, 0.25);
        }}

        .container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 28px 24px 0 24px;
        }}

        /* Tarjetas de Métricas */
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 16px;
            margin-bottom: 36px;
        }}

        .stat-card {{
            background-color: var(--white);
            border: 1px solid var(--black);
            border-top: 4px solid var(--olive);
            padding: 18px 20px;
            box-shadow: 4px 4px 0px var(--black);
        }}

        .stat-card.accent-burgundy {{
            border-top-color: var(--burgundy);
        }}

        .stat-label {{
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: var(--olive);
            font-weight: 700;
        }}

        .stat-card.accent-burgundy .stat-label {{
            color: var(--burgundy);
        }}

        .stat-value {{
            font-size: 30px;
            font-weight: 800;
            color: var(--black);
            margin-top: 4px;
        }}

        /* Secciones y Tablas */
        .section-block {{
            margin-bottom: 40px;
        }}

        .section-title {{
            display: flex;
            align-items: center;
            gap: 12px;
            font-size: 20px;
            font-weight: 700;
            color: var(--black);
            margin-bottom: 14px;
            padding-bottom: 8px;
            border-bottom: 2px solid var(--black);
        }}

        .section-num {{
            background-color: var(--burgundy);
            color: var(--white);
            font-size: 13px;
            font-weight: 700;
            padding: 3px 9px;
        }}

        .table-wrapper {{
            background-color: var(--white);
            border: 1px solid var(--black);
            box-shadow: 4px 4px 0px var(--black);
            overflow-x: auto;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 14px;
        }}

        thead th {{
            background-color: var(--olive);
            color: var(--white);
            font-weight: 600;
            text-transform: uppercase;
            font-size: 12px;
            letter-spacing: 0.8px;
            padding: 13px 16px;
            text-align: left;
            border-bottom: 2px solid var(--black);
        }}

        tbody td {{
            padding: 11px 16px;
            border-bottom: 1px solid var(--border-subtle);
            vertical-align: middle;
        }}

        tbody tr:last-child td {{
            border-bottom: none;
        }}

        tbody tr:hover {{
            background-color: #F2F1EC;
        }}

        .col-num {{
            font-variant-numeric: tabular-nums;
            font-weight: 600;
            width: 70px;
        }}

        .col-res {{
            font-family: 'Consolas', 'Courier New', monospace;
            font-weight: 700;
            font-size: 15px;
        }}

        .lexema-pill {{
            font-family: 'Consolas', 'Courier New', monospace;
            background-color: #F2F1EC;
            border: 1px solid #D5D2C6;
            padding: 2px 7px;
            font-size: 13px;
            color: var(--black);
        }}

        .badge-token {{
            display: inline-block;
            background-color: var(--olive);
            color: var(--white);
            font-size: 11px;
            font-weight: 600;
            padding: 3px 8px;
            letter-spacing: 0.5px;
        }}

        .badge-error {{
            display: inline-block;
            background-color: var(--burgundy);
            color: var(--white);
            font-size: 11px;
            font-weight: 700;
            padding: 3px 8px;
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }}

        .status-ok {{
            display: inline-block;
            background-color: var(--olive);
            color: var(--white);
            font-size: 12px;
            font-weight: 700;
            padding: 3px 10px;
        }}

        .status-err {{
            display: inline-block;
            background-color: var(--burgundy);
            color: var(--white);
            font-size: 12px;
            font-weight: 700;
            padding: 3px 10px;
        }}

        .empty-msg {{
            text-align: center;
            padding: 24px;
            color: var(--olive);
            font-style: italic;
        }}

        /* Árboles de Operaciones */
        .tree-card {{
            background-color: var(--white);
            border: 1px solid var(--black);
            box-shadow: 4px 4px 0px var(--black);
            margin-bottom: 24px;
        }}

        .tree-header {{
            background-color: var(--black);
            color: var(--white);
            padding: 12px 18px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
        }}

        .tree-title {{
            font-weight: 700;
            font-size: 15px;
        }}

        .tree-result {{
            background-color: var(--burgundy);
            color: var(--white);
            padding: 3px 10px;
            font-size: 13px;
            font-weight: 700;
            font-family: 'Consolas', monospace;
        }}

        .tree-canvas {{
            padding: 20px;
            overflow-x: auto;
            display: flex;
            justify-content: center;
            background-color: var(--white);
        }}
    </style>
</head>
<body>
    <header class="hero-header">
        <div class="hero-inner">
            <div>
                <span class="hero-tag">Analizador Léxico LSON · FIUSAC</span>
                <h1>{self._escapar_html(titulo)}</h1>
            </div>
            <div class="hero-meta">
                <strong>Carné:</strong> {self.carnet}
            </div>
        </div>
    </header>

    <main class="container">
        <section class="stats-grid">
            <div class="stat-card">
                <div class="stat-label">Lexemas Reconocidos</div>
                <div class="stat-value">{len(tokens)}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Operaciones Exitosas</div>
                <div class="stat-value">{ops_exitosas} / {len(operaciones)}</div>
            </div>
            <div class="stat-card accent-burgundy">
                <div class="stat-label">Errores Detectados</div>
                <div class="stat-value">{len(errores)}</div>
            </div>
        </section>

        <section class="section-block">
            <h2 class="section-title"><span class="section-num">01</span> Tabla de Lexemas</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>No.</th>
                            <th>Lexema</th>
                            <th>Tipo de Token</th>
                            <th>Fila</th>
                            <th>Columna</th>
                        </tr>
                    </thead>
                    <tbody>{filas_tokens}</tbody>
                </table>
            </div>
        </section>

        <section class="section-block">
            <h2 class="section-title"><span class="section-num">02</span> Tabla de Errores</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>No.</th>
                            <th>Categoría</th>
                            <th>Lexema Relacionado</th>
                            <th>Descripción</th>
                            <th>Fila</th>
                            <th>Columna</th>
                        </tr>
                    </thead>
                    <tbody>{filas_errores}</tbody>
                </table>
            </div>
        </section>

        <section class="section-block">
            <h2 class="section-title"><span class="section-num">03</span> Tabla de Operaciones</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>No.</th>
                            <th>Operación</th>
                            <th>Operandos</th>
                            <th>Resultado</th>
                            <th>Estado</th>
                        </tr>
                    </thead>
                    <tbody>{filas_ops}</tbody>
                </table>
            </div>
        </section>

        <section class="section-block">
            <h2 class="section-title"><span class="section-num">04</span> Árboles de Operaciones Válidas</h2>
            {arboles_html if arboles_html else '<div class="table-wrapper"><p class="empty-msg">No hay operaciones válidas para graficar.</p></div>'}
        </section>
    </main>
</body>
</html>"""

        with open(ruta, "w", encoding="utf-8") as f:
            f.write(html)
        return ruta

    def _escapar_html(self, texto):
        return (str(texto)
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;"))

    def _calcular_ancho_subarbol(self, nodo):
        if nodo is None:
            return 0
        if nodo.es_hoja:
            return 140
        ancho_izq = self._calcular_ancho_subarbol(nodo.izq)
        ancho_der = self._calcular_ancho_subarbol(nodo.der)
        return max(160, ancho_izq + ancho_der)

    def _altura_arbol(self, nodo):
        if nodo is None:
            return 0
        return 1 + max(self._altura_arbol(nodo.izq), self._altura_arbol(nodo.der))

    def _renderizar_arbol_svg(self, raiz, bg_color, fg_color, forma):
        ancho_total = max(340, self._calcular_ancho_subarbol(raiz) + 40)
        niveles = self._altura_arbol(raiz)
        alto_total = max(150, niveles * 115 + 40)

        elementos = []

        def dibujar(nodo, x, y, ancho_disp):
            if nodo is None:
                return
            sig_y = y + 105

            if nodo.izq and nodo.der:
                x_izq = x - ancho_disp / 4
                x_der = x + ancho_disp / 4
                elementos.append(f'<line x1="{x}" y1="{y}" x2="{x_izq}" y2="{sig_y}" stroke="#000000" stroke-width="2"/>')
                elementos.append(f'<line x1="{x}" y1="{y}" x2="{x_der}" y2="{sig_y}" stroke="#000000" stroke-width="2"/>')
                dibujar(nodo.izq, x_izq, sig_y, ancho_disp / 2)
                dibujar(nodo.der, x_der, sig_y, ancho_disp / 2)
            elif nodo.izq:
                elementos.append(f'<line x1="{x}" y1="{y}" x2="{x}" y2="{sig_y}" stroke="#000000" stroke-width="2"/>')
                dibujar(nodo.izq, x, sig_y, ancho_disp)

            if nodo.es_hoja:
                texto_nodo = str(nodo.etiqueta)
            else:
                val_fmt = round(nodo.valor_calculado, 4) if isinstance(nodo.valor_calculado, float) else nodo.valor_calculado
                texto_nodo = f"{nodo.etiqueta}\\n({val_fmt})"

            if forma in ("rectangulo", "cuadrado", "box"):
                elementos.append(
                    f'<rect x="{x-64}" y="{y-27}" width="128" height="54" rx="4" '
                    f'fill="{bg_color}" stroke="#000000" stroke-width="2"/>'
                )
            elif forma in ("rombo", "diamante", "diamond"):
                puntos = f"{x},{y-35} {x+70},{y} {x},{y+35} {x-70},{y}"
                elementos.append(
                    f'<polygon points="{puntos}" fill="{bg_color}" stroke="#000000" stroke-width="2"/>'
                )
            else:
                elementos.append(
                    f'<ellipse cx="{x}" cy="{y}" rx="66" ry="29" '
                    f'fill="{bg_color}" stroke="#000000" stroke-width="2"/>'
                )

            lineas = texto_nodo.split("\\n")
            if len(lineas) == 1:
                elementos.append(
                    f'<text x="{x}" y="{y+5}" text-anchor="middle" fill="{fg_color}" '
                    f'font-family="Segoe UI, Arial, sans-serif" font-size="13" font-weight="bold">{self._escapar_html(lineas[0])}</text>'
                )
            else:
                elementos.append(
                    f'<text x="{x}" y="{y-4}" text-anchor="middle" fill="{fg_color}" '
                    f'font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="bold">{self._escapar_html(lineas[0])}</text>'
                )
                elementos.append(
                    f'<text x="{x}" y="{y+14}" text-anchor="middle" fill="{fg_color}" '
                    f'font-family="Consolas, monospace" font-size="12" font-weight="bold">{self._escapar_html(lineas[1])}</text>'
                )

        dibujar(raiz, ancho_total / 2, 52, ancho_total - 40)
        return f'<svg width="{ancho_total}" height="{alto_total}" xmlns="http://www.w3.org/2000/svg">{"".join(elementos)}</svg>'