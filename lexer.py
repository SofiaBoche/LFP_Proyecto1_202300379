class Token:
    def __init__(self, tipo, lexema, fila, columna):
        self.tipo = tipo
        self.lexema = lexema
        self.fila = fila
        self.columna = columna

    def __repr__(self):
        return f"Token({self.tipo}, {self.lexema!r}, {self.fila}:{self.columna})"


class ErrorAnalizador:
    def __init__(self, categoria, lexema, descripcion, fila, columna):
        self.categoria = categoria 
        self.lexema = lexema
        self.descripcion = descripcion
        self.fila = fila
        self.columna = columna


class AnalizadorLexico:
    def __init__(self, texto):
        self.texto = texto
        self.longitud = len(texto)
        self.pos = 0
        self.fila = 1
        self.columna = 1
        self.tokens = []
        self.errores = []

    def _avanzar(self):
        if self.pos < self.longitud:
            char = self.texto[self.pos]
            self.pos += 1
            if char == '\n':
                self.fila += 1
                self.columna = 1
            else:
                self.columna += 1
            return char
        return None

    def _mirar(self):
        if self.pos < self.longitud:
            return self.texto[self.pos]
        return None

    def analizar(self):
        simbolos = {
            '{': 'LLAVE_ABRE',
            '}': 'LLAVE_CIERRA',
            '[': 'CORCHETE_ABRE',
            ']': 'CORCHETE_CIERRA',
            ':': 'DOS_PUNTOS',
            ';': 'PUNTO_Y_COMA'
        }

        while self.pos < self.longitud:
            char = self._mirar()
            inicio_fila = self.fila
            inicio_col = self.columna

            # Ignorar espacios en blanco y saltos de línea
            if char in (' ', '\t', '\r', '\n'):
                self._avanzar()
                continue

            # Delimitadores y separadores de LSON
            if char in simbolos:
                self._avanzar()
                self.tokens.append(Token(simbolos[char], char, inicio_fila, inicio_col))
                continue

            # Estado 1: Cadenas entre comillas dobles (sin saltos de línea)
            if char == '"':
                self._leer_cadena(inicio_fila, inicio_col)
                continue

            # Estado 2 y 3: Números enteros o decimales con signo negativo opcional
            if char.isdigit() or char == '-':
                self._leer_numero(inicio_fila, inicio_col)
                continue

            # Cualquier otro símbolo (como comas ',' o letras sin comillas) es error léxico
            self._avanzar()
            self.errores.append(
                ErrorAnalizador(
                    "Léxico",
                    char,
                    f"Carácter no reconocido o inválido en LSON: '{char}'",
                    inicio_fila,
                    inicio_col
                )
            )

        return self.tokens, self.errores

    def _leer_cadena(self, inicio_fila, inicio_col):
        lexema = self._avanzar() 
        cerrada = False

        while self.pos < self.longitud:
            char = self._mirar()
            if char == '\n' or char == '\r':
                self.errores.append(
                    ErrorAnalizador(
                        "Léxico",
                        lexema,
                        "Cadena de texto sin cerrar antes del salto de línea.",
                        inicio_fila,
                        inicio_col
                    )
                )
                return
            lexema += self._avanzar()
            if char == '"':
                cerrada = True
                break

        if cerrada:
            contenido = lexema[1:-1]
            palabras_clave = {
                "Operaciones", "Operacion", "Valor1", "Valor2",
                "Texto", "Color-Fondo-Nodo", "Color-Fuente-Nodo", "Forma-Nodo"
            }
            operaciones = {
                "SUMA", "RESTA", "MULTIPLICACION", "DIVISION",
                "POTENCIA", "RAIZ", "INVERSO", "SENO", "COSENO", "TANGENTE", "MOD"
            }
            if contenido in palabras_clave:
                tipo = "PALABRA_CLAVE"
            elif contenido in operaciones:
                tipo = "OPERADOR"
            else:
                tipo = "CADENA"

            self.tokens.append(Token(tipo, lexema, inicio_fila, inicio_col))
        else:
            self.errores.append(
                ErrorAnalizador(
                    "Léxico",
                    lexema,
                    "Cadena de texto sin cerrar al final del archivo.",
                    inicio_fila,
                    inicio_col
                )
            )

    def _leer_numero(self, inicio_fila, inicio_col):
        lexema = ""
        if self._mirar() == '-':
            lexema += self._avanzar()
            if self._mirar() is None or not self._mirar().isdigit():
                self.errores.append(
                    ErrorAnalizador(
                        "Léxico",
                        lexema,
                        "Signo '-' aislado; se esperaba un dígito.",
                        inicio_fila,
                        inicio_col
                    )
                )
                return

        while self._mirar() is not None and self._mirar().isdigit():
            lexema += self._avanzar()

        if self._mirar() == '.':
            lexema += self._avanzar()
            if self._mirar() is None or not self._mirar().isdigit():
                self.errores.append(
                    ErrorAnalizador(
                        "Léxico",
                        lexema,
                        "Número decimal mal formado; falta parte decimal después del punto.",
                        inicio_fila,
                        inicio_col
                    )
                )
                return
            while self._mirar() is not None and self._mirar().isdigit():
                lexema += self._avanzar()
            self.tokens.append(Token("NUMERO_DECIMAL", lexema, inicio_fila, inicio_col))
        else:
            self.tokens.append(Token("NUMERO_ENTERO", lexema, inicio_fila, inicio_col))