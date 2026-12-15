import math
from lexer import ErrorAnalizador


class NodoOperacion:
    """Representa un nodo del árbol de expresión (operación o número)."""
    def __init__(self, etiqueta, valor_calculado=None, es_hoja=False, izq=None, der=None):
        self.etiqueta = etiqueta          
        self.valor_calculado = valor_calculado
        self.es_hoja = es_hoja
        self.izq = izq
        self.der = der


class ResultadoOperacionReporte:
    """Almacena la fila para la Tabla de Operaciones."""
    def __init__(self, numero, operacion, operandos_str, resultado_str, estado, arbol=None):
        self.numero = numero
        self.operacion = operacion
        self.operandos_str = operandos_str
        self.resultado_str = resultado_str
        self.estado = estado  
        self.arbol = arbol


class AnalizadorEstructuraYEvaluador:
    OPERACIONES_BINARIAS = {
        "SUMA", "RESTA", "MULTIPLICACION", "DIVISION", "POTENCIA", "RAIZ", "MOD"
    }
    OPERACIONES_UNARIAS = {
        "INVERSO", "SENO", "COSENO", "TANGENTE"
    }
    CLAVES_ESTILO = {
        "Texto", "Color-Fondo-Nodo", "Color-Fuente-Nodo", "Forma-Nodo"
    }

    def __init__(self, tokens, errores_previos):
        self.tokens = tokens
        self.pos = 0
        self.errores = list(errores_previos)
        self.reporte_operaciones = []
        self.estilo = {
            "Texto": "Resultado de operaciones",
            "Color-Fondo-Nodo": "Amarillo",
            "Color-Fuente-Nodo": "Negro",
            "Forma-Nodo": "Circulo"
        }

    def _actual(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def _consumir(self, tipo_esperado=None, lexema_esperado=None):
        tok = self._actual()
        if tok is None:
            ultima_fila = self.tokens[-1].fila if self.tokens else 1
            ultima_col = self.tokens[-1].columna if self.tokens else 1
            desc = f"Fin de archivo inesperado; se esperaba {tipo_esperado or lexema_esperado}."
            self.errores.append(ErrorAnalizador("Estructura", "EOF", desc, ultima_fila, ultima_col))
            return None

        if tipo_esperado and tok.tipo != tipo_esperado:
            self.errores.append(
                ErrorAnalizador(
                    "Estructura",
                    tok.lexema,
                    f"Se esperaba token de tipo {tipo_esperado}, pero se encontró '{tok.lexema}'.",
                    tok.fila,
                    tok.columna
                )
            )
            return None

        if lexema_esperado and tok.lexema != lexema_esperado:
            self.errores.append(
                ErrorAnalizador(
                    "Estructura",
                    tok.lexema,
                    f"Se esperaba '{lexema_esperado}', pero se encontró '{tok.lexema}'.",
                    tok.fila,
                    tok.columna
                )
            )
            return None

        self.pos += 1
        return tok

    def analizar_y_evaluar(self):
        if not self.tokens:
            return self.reporte_operaciones, self.estilo, self.errores

        if self._consumir("LLAVE_ABRE") is None:
            return self.reporte_operaciones, self.estilo, self.errores

        tiene_operaciones = False
        lista_nodos_op = []

        while self._actual() is not None and self._actual().tipo != "LLAVE_CIERRA":
            tok_clave = self._consumir("PALABRA_CLAVE")
            if tok_clave is None:
                while self._actual() and self._actual().tipo not in ("PUNTO_Y_COMA", "LLAVE_CIERRA"):
                    self.pos += 1
                if self._actual() and self._actual().tipo == "PUNTO_Y_COMA":
                    self.pos += 1
                continue

            clave = tok_clave.lexema[1:-1]
            if self._consumir("DOS_PUNTOS") is None:
                break

            if clave == "Operaciones":
                tiene_operaciones = True
                lista_nodos_op = self._parsear_lista_operaciones()
            elif clave in self.CLAVES_ESTILO:
                tok_val = self._consumir("CADENA")
                if tok_val:
                    self.estilo[clave] = tok_val.lexema[1:-1]
            else:
                self.errores.append(
                    ErrorAnalizador(
                        "Estructura",
                        tok_clave.lexema,
                        f"Clave '{clave}' no permitida en el objeto raíz de LSON.",
                        tok_clave.fila,
                        tok_clave.columna
                    )
                )

            if self._actual() and self._actual().tipo == "PUNTO_Y_COMA":
                self._consumir("PUNTO_Y_COMA")
                if self._actual() and self._actual().tipo == "LLAVE_CIERRA":
                    tok_err = self._actual()
                    self.errores.append(
                        ErrorAnalizador(
                            "Estructura",
                            ";",
                            "Punto y coma ';' sobrante antes de cerrar el objeto '}'.",
                            tok_err.fila,
                            tok_err.columna
                        )
                    )
            elif self._actual() and self._actual().tipo != "LLAVE_CIERRA":
                tok_err = self._actual()
                self.errores.append(
                    ErrorAnalizador(
                        "Estructura",
                        tok_err.lexema,
                        "Se esperaba ';' para separar los elementos del objeto.",
                        tok_err.fila,
                        tok_err.columna
                    )
                )
                break

        self._consumir("LLAVE_CIERRA")

        if self._actual() is not None:
            tok_extra = self._actual()
            self.errores.append(
                ErrorAnalizador(
                    "Estructura",
                    tok_extra.lexema,
                    "Contenido inesperado después de cerrar el objeto raíz.",
                    tok_extra.fila,
                    tok_extra.columna
                )
            )

        if not tiene_operaciones:
            self.errores.append(
                ErrorAnalizador(
                    "Estructura",
                    "{}",
                    "El objeto raíz debe contener obligatoriamente la clave 'Operaciones'.",
                    1,
                    1
                )
            )

        for idx, op_dict in enumerate(lista_nodos_op, start=1):
            self._procesar_operacion_principal(idx, op_dict)

        return self.reporte_operaciones, self.estilo, self.errores

    def _parsear_lista_operaciones(self):
        operaciones = []
        if self._consumir("CORCHETE_ABRE") is None:
            return operaciones

        while self._actual() is not None and self._actual().tipo != "CORCHETE_CIERRA":
            op_obj = self._parsear_objeto_operacion()
            if op_obj is not None:
                operaciones.append(op_obj)

            if self._actual() and self._actual().tipo == "PUNTO_Y_COMA":
                self._consumir("PUNTO_Y_COMA")
                if self._actual() and self._actual().tipo == "CORCHETE_CIERRA":
                    tok_err = self._actual()
                    self.errores.append(
                        ErrorAnalizador(
                            "Estructura",
                            ";",
                            "Punto y coma ';' sobrante antes de cerrar la lista ']'.",
                            tok_err.fila,
                            tok_err.columna
                        )
                    )
            elif self._actual() and self._actual().tipo != "CORCHETE_CIERRA":
                tok_err = self._actual()
                self.errores.append(
                    ErrorAnalizador(
                        "Estructura",
                        tok_err.lexema,
                        "Las operaciones dentro de '[]' deben separarse con ';'.",
                        tok_err.fila,
                        tok_err.columna
                    )
                )
                break

        self._consumir("CORCHETE_CIERRA")
        return operaciones

    def _parsear_objeto_operacion(self):
        tok_inicio = self._consumir("LLAVE_ABRE")
        if tok_inicio is None:
            return None

        datos = {"_fila": tok_inicio.fila, "_columna": tok_inicio.columna}

        while self._actual() is not None and self._actual().tipo != "LLAVE_CIERRA":
            tok_clave = self._consumir("PALABRA_CLAVE")
            if tok_clave is None:
                while self._actual() and self._actual().tipo not in ("PUNTO_Y_COMA", "LLAVE_CIERRA"):
                    self.pos += 1
                if self._actual() and self._actual().tipo == "PUNTO_Y_COMA":
                    self.pos += 1
                continue

            clave = tok_clave.lexema[1:-1]
            if self._consumir("DOS_PUNTOS") is None:
                break

            if clave == "Operacion":
                tok_op = self._actual()
                if tok_op and tok_op.tipo == "OPERADOR":
                    self._consumir("OPERADOR")
                    datos["Operacion"] = tok_op.lexema[1:-1]
                    datos["_op_tok"] = tok_op
                else:
                    lex = tok_op.lexema if tok_op else "EOF"
                    f = tok_op.fila if tok_op else tok_clave.fila
                    c = tok_op.columna if tok_op else tok_clave.columna
                    self.errores.append(
                        ErrorAnalizador(
                            "Estructura",
                            lex,
                            f"Operación matemática inválida o no reconocida: {lex}.",
                            f,
                            c
                        )
                    )
                    if tok_op:
                        self.pos += 1
                    datos["Operacion"] = None

            elif clave in ("Valor1", "Valor2"):
                tok_val = self._actual()
                if tok_val is None:
                    break
                if tok_val.tipo in ("NUMERO_ENTERO", "NUMERO_DECIMAL"):
                    self._consumir()
                    num = float(tok_val.lexema) if tok_val.tipo == "NUMERO_DECIMAL" else int(tok_val.lexema)
                    datos[clave] = ("NUM", num, tok_val)
                elif tok_val.tipo == "LLAVE_ABRE":
                    sub_op = self._parsear_objeto_operacion()
                    datos[clave] = ("SUB", sub_op, tok_val)
                else:
                    self.errores.append(
                        ErrorAnalizador(
                            "Estructura",
                            tok_val.lexema,
                            f"'{clave}' debe ser un número o una operación anidada, se encontró '{tok_val.lexema}'.",
                            tok_val.fila,
                            tok_val.columna
                        )
                    )
                    self.pos += 1
            else:
                self.errores.append(
                    ErrorAnalizador(
                        "Estructura",
                        tok_clave.lexema,
                        f"Clave '{clave}' no válida dentro de un objeto de operación.",
                        tok_clave.fila,
                        tok_clave.columna
                    )
                )
                if self._actual():
                    self.pos += 1

            if self._actual() and self._actual().tipo == "PUNTO_Y_COMA":
                self._consumir("PUNTO_Y_COMA")
                if self._actual() and self._actual().tipo == "LLAVE_CIERRA":
                    tok_err = self._actual()
                    self.errores.append(
                        ErrorAnalizador(
                            "Estructura",
                            ";",
                            "Punto y coma ';' sobrante dentro del objeto de operación.",
                            tok_err.fila,
                            tok_err.columna
                        )
                    )
            elif self._actual() and self._actual().tipo != "LLAVE_CIERRA":
                tok_err = self._actual()
                self.errores.append(
                    ErrorAnalizador(
                        "Estructura",
                        tok_err.lexema,
                        "Se esperaba ';' después del par clave-valor.",
                        tok_err.fila,
                        tok_err.columna
                    )
                )
                break

        self._consumir("LLAVE_CIERRA")
        return datos

    def _procesar_operacion_principal(self, numero, op_dict):
        nombre_op = op_dict.get("Operacion") or "DESCONOCIDA"
        nodo, err_msg = self._evaluar_nodo(op_dict)

        if nodo is not None and err_msg is None:
            operandos_desc = self._describir_operandos(op_dict)
            res_formateado = round(nodo.valor_calculado, 6) if isinstance(nodo.valor_calculado, float) else nodo.valor_calculado
            self.reporte_operaciones.append(
                ResultadoOperacionReporte(
                    numero=numero,
                    operacion=nombre_op,
                    operandos_str=operandos_desc,
                    resultado_str=str(res_formateado),
                    estado="Exitosa",
                    arbol=nodo
                )
            )
        else:
            operandos_desc = self._describir_operandos(op_dict)
            self.reporte_operaciones.append(
                ResultadoOperacionReporte(
                    numero=numero,
                    operacion=nombre_op,
                    operandos_str=operandos_desc,
                    resultado_str="Error",
                    estado="Error",
                    arbol=None
                )
            )

    def _describir_operandos(self, op_dict):
        partes = []
        for k in ("Valor1", "Valor2"):
            if k in op_dict:
                tipo, val, _ = op_dict[k]
                if tipo == "NUM":
                    partes.append(f"{k}={val}")
                elif tipo == "SUB" and isinstance(val, dict):
                    sub_nom = val.get("Operacion", "SubOp")
                    partes.append(f"{k}={sub_nom}(...)")
        return ", ".join(partes) if partes else "N/A"

    def _evaluar_nodo(self, op_dict):
        if not isinstance(op_dict, dict):
            return None, "Estructura de operación inválida."

        op = op_dict.get("Operacion")
        fila = op_dict.get("_fila", 1)
        col = op_dict.get("_columna", 1)
        op_tok = op_dict.get("_op_tok")
        if op_tok:
            fila, col = op_tok.fila, op_tok.columna

        if not op:
            return None, "Falta la clave 'Operacion'."

        tiene_v1 = "Valor1" in op_dict
        tiene_v2 = "Valor2" in op_dict

        if op in self.OPERACIONES_BINARIAS:
            if not tiene_v1 or not tiene_v2:
                msg = f"La operación binaria '{op}' requiere exactamente Valor1 y Valor2."
                self.errores.append(ErrorAnalizador("Estructura", op, msg, fila, col))
                return None, msg
        elif op in self.OPERACIONES_UNARIAS:
            if not tiene_v1 or tiene_v2:
                msg = f"La operación unaria '{op}' requiere únicamente Valor1."
                self.errores.append(ErrorAnalizador("Estructura", op, msg, fila, col))
                return None, msg

        nodo_izq, val1, err1 = self._resolver_operando(op_dict["Valor1"])
        if err1:
            return None, err1

        nodo_der, val2 = None, None
        if op in self.OPERACIONES_BINARIAS:
            nodo_der, val2, err2 = self._resolver_operando(op_dict["Valor2"])
            if err2:
                return None, err2

        resultado, err_mat = self._calcular(op, val1, val2, fila, col)
        if err_mat:
            return None, err_mat

        nodo_actual = NodoOperacion(
            etiqueta=op,
            valor_calculado=resultado,
            es_hoja=False,
            izq=nodo_izq,
            der=nodo_der
        )
        return nodo_actual, None

    def _resolver_operando(self, tupla_val):
        tipo, contenido, tok = tupla_val
        if tipo == "NUM":
            return NodoOperacion(etiqueta=str(contenido), valor_calculado=contenido, es_hoja=True), contenido, None
        elif tipo == "SUB":
            nodo_sub, err = self._evaluar_nodo(contenido)
            if err:
                return None, None, err
            return nodo_sub, nodo_sub.valor_calculado, None
        return None, None, "Operando inválido."

    def _calcular(self, op, v1, v2, fila, col):
        try:
            if op == "SUMA":
                return v1 + v2, None
            elif op == "RESTA":
                return v1 - v2, None
            elif op == "MULTIPLICACION":
                return v1 * v2, None
            elif op == "DIVISION":
                if v2 == 0:
                    msg = "División entre cero no permitida."
                    self.errores.append(ErrorAnalizador("Matemático", op, msg, fila, col))
                    return None, msg
                return v1 / v2, None
            elif op == "MOD":
                if v2 == 0:
                    msg = "Módulo entre cero no permitido."
                    self.errores.append(ErrorAnalizador("Matemático", op, msg, fila, col))
                    return None, msg
                return v1 % v2, None
            elif op == "POTENCIA":
                return math.pow(v1, v2), None
            elif op == "RAIZ":
                if not isinstance(v2, int) or v2 <= 0:
                    msg = f"El índice de RAIZ (Valor2={v2}) debe ser un entero positivo."
                    self.errores.append(ErrorAnalizador("Matemático", op, msg, fila, col))
                    return None, msg
                if v2 % 2 == 0 and v1 < 0:
                    msg = f"Raíz de índice par ({v2}) de número negativo ({v1}) no produce resultado real."
                    self.errores.append(ErrorAnalizador("Matemático", op, msg, fila, col))
                    return None, msg
                if v1 < 0:
                    return -((-v1) ** (1.0 / v2)), None
                return v1 ** (1.0 / v2), None
            elif op == "INVERSO":
                if v1 == 0:
                    msg = "El inverso de cero (1/0) no está definido."
                    self.errores.append(ErrorAnalizador("Matemático", op, msg, fila, col))
                    return None, msg
                return 1.0 / v1, None
            elif op == "SENO":
                return math.sin(math.radians(v1)), None
            elif op == "COSENO":
                return math.cos(math.radians(v1)), None
            elif op == "TANGENTE":

                if abs((v1 - 90) % 180) < 1e-9:
                    msg = f"La tangente es indefinida para el ángulo {v1}° (90 + 180k)."
                    self.errores.append(ErrorAnalizador("Matemático", op, msg, fila, col))
                    return None, msg
                return math.tan(math.radians(v1)), None
        except Exception as exc:
            msg = f"Error aritmético ejecutando {op}: {exc}"
            self.errores.append(ErrorAnalizador("Matemático", op, msg, fila, col))
            return None, msg

        return None, "Operación desconocida."