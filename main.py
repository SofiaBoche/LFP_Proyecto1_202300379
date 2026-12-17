import os
import webbrowser
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

from lexer import AnalizadorLexico
from parser_eval import AnalizadorEstructuraYEvaluador
from reporter import GeneradorReportes

CARNET = "202300379"
NOMBRE_ESTUDIANTE = "Mónica Sofia Boche Figueroa"
CURSO = "Lenguajes Formales y de Programación"

class AplicacionLSON:
    def __init__(self, root):
        self.root = root
        self.root.title(f"Analizador Léxico LSON - Carné {CARNET}")
        self.root.geometry("950x650")

        self.archivo_actual = None
        self.ultimos_errores = []

        self._crear_menu()
        self._crear_widgets()

    def _crear_menu(self):
        barra_menu = tk.Menu(self.root)

        menu_archivo = tk.Menu(barra_menu, tearoff=0)
        menu_archivo.add_command(label="Abrir", command=self.abrir_archivo)
        menu_archivo.add_command(label="Guardar", command=self.guardar_archivo)
        menu_archivo.add_command(label="Guardar como", command=self.guardar_como)
        menu_archivo.add_separator()
        menu_archivo.add_command(label="Analizar", command=self.analizar_contenido)
        menu_archivo.add_command(label="Errores", command=self.mostrar_errores)
        menu_archivo.add_separator()
        menu_archivo.add_command(label="Salir", command=self.root.quit)
        barra_menu.add_cascade(label="Archivo", menu=menu_archivo)

        menu_ayuda = tk.Menu(barra_menu, tearoff=0)
        menu_ayuda.add_command(label="Manual de Usuario", command=lambda: self.abrir_manual("Manual_Usuario.pdf"))
        menu_ayuda.add_command(label="Manual Técnico", command=lambda: self.abrir_manual("Manual_Tecnico.pdf"))
        menu_ayuda.add_separator()
        menu_ayuda.add_command(label="Temas de Ayuda", command=self.mostrar_acerca_de)
        barra_menu.add_cascade(label="Ayuda", menu=menu_ayuda)

        self.root.config(menu=barra_menu)

    def _crear_widgets(self):
        frame_top = tk.Frame(self.root, pady=6, padx=10, bg="#e8eaf6")
        frame_top.pack(fill=tk.X)

        tk.Button(frame_top, text="Abrir (.lson)", command=self.abrir_archivo, bg="#3949ab", fg="white").pack(side=tk.LEFT, padx=4)
        tk.Button(frame_top, text="Guardar", command=self.guardar_archivo, bg="#3949ab", fg="white").pack(side=tk.LEFT, padx=4)
        tk.Button(frame_top, text="▶ Analizar", command=self.analizar_contenido, bg="#2e7d32", fg="white", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=12)
        tk.Button(frame_top, text="Ver Errores", command=self.mostrar_errores, bg="#c62828", fg="white").pack(side=tk.LEFT, padx=4)

        self.lbl_archivo = tk.Label(frame_top, text="Archivo: Nuevo (sin guardar)", bg="#e8eaf6", fg="#1a237e")
        self.lbl_archivo.pack(side=tk.RIGHT, padx=6)

        paned = tk.PanedWindow(self.root, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        frame_editor = tk.LabelFrame(paned, text="Editor de código LSON")
        self.editor = scrolledtext.ScrolledText(frame_editor, font=("Consolas", 11), undo=True)
        self.editor.pack(fill=tk.BOTH, expand=True)
        paned.add(frame_editor, height=400)

        frame_consola = tk.LabelFrame(paned, text="Consola de resultados y estado")
        self.consola = scrolledtext.ScrolledText(frame_consola, font=("Consolas", 10), bg="#1e1e1e", fg="#d4d4d4", state=tk.DISABLED)
        self.consola.pack(fill=tk.BOTH, expand=True)
        paned.add(frame_consola, height=180)

    def _escribir_consola(self, mensaje):
        self.consola.config(state=tk.NORMAL)
        self.consola.delete("1.0", tk.END)
        self.consola.insert(tk.END, mensaje)
        self.consola.config(state=tk.DISABLED)

    def abrir_archivo(self):
        ruta = filedialog.askopenfilename(
            title="Seleccionar archivo LSON",
            filetypes=[("Archivos LSON", "*.lson"), ("Todos los archivos", "*.*")]
        )
        if ruta:
            with open(ruta, "r", encoding="utf-8") as f:
                contenido = f.read()
            self.editor.delete("1.0", tk.END)
            self.editor.insert(tk.END, contenido)
            self.archivo_actual = ruta
            self.lbl_archivo.config(text=f"Archivo: {os.path.basename(ruta)}")
            self._escribir_consola(f"Archivo cargado correctamente: {ruta}\n")

    def guardar_archivo(self):
        if not self.archivo_actual:
            self.guardar_como()
            return
        with open(self.archivo_actual, "w", encoding="utf-8") as f:
            f.write(self.editor.get("1.0", tk.END))
        messagebox.showinfo("Guardar", "Archivo guardado exitosamente.")

    def guardar_como(self):
        ruta = filedialog.asksaveasfilename(
            title="Guardar archivo LSON como",
            defaultextension=".lson",
            filetypes=[("Archivos LSON", "*.lson"), ("Todos los archivos", "*.*")]
        )
        if ruta:
            self.archivo_actual = ruta
            self.guardar_archivo()
            self.lbl_archivo.config(text=f"Archivo: {os.path.basename(ruta)}")

    def analizar_contenido(self):
        codigo = self.editor.get("1.0", tk.END).strip()
        if not codigo:
            messagebox.showwarning("Advertencia", "El editor está vacío. Escribe o abre un archivo LSON.")
            return

        lexer = AnalizadorLexico(codigo)
        tokens, errores_lexicos = lexer.analizar()

        evaluador = AnalizadorEstructuraYEvaluador(tokens, errores_lexicos)
        operaciones, estilo, todos_errores = evaluador.analizar_y_evaluar()
        self.ultimos_errores = todos_errores

        carpeta = os.path.dirname(self.archivo_actual) if self.archivo_actual else os.getcwd()
        generador = GeneradorReportes(CARNET)
        ruta_json = generador.generar_json_errores(todos_errores, carpeta)
        ruta_html = generador.generar_html_resultados(tokens, todos_errores, operaciones, estilo, carpeta)

        resumen = [
            f"=== ANÁLISIS COMPLETADO ===",
            f"Tokens reconocidos: {len(tokens)}",
            f"Operaciones procesadas: {len(operaciones)}",
            f"Errores detectados: {len(todos_errores)}",
            f"Archivo JSON de errores: {ruta_json}",
            f"Reporte HTML y árboles: {ruta_html}\n",
            "--- Resumen de Operaciones ---"
        ]
        for op in operaciones:
            resumen.append(f"  #{op.numero} {op.operacion} ({op.operandos_str}) => {op.resultado_str} [{op.estado}]")

        self._escribir_consola("\n".join(resumen))
        webbrowser.open(f"file://{os.path.abspath(ruta_html)}")

    def mostrar_errores(self):
        if not self.ultimos_errores:
            messagebox.showinfo("Errores", "No hay errores registrados (o aún no se ha ejecutado un análisis).")
            return

        ventana = tk.Toplevel(self.root)
        ventana.title("Errores Detectados")
        ventana.geometry("720x400")

        txt = scrolledtext.ScrolledText(ventana, font=("Consolas", 10))
        txt.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        for idx, err in enumerate(self.ultimos_errores, start=1):
            txt.insert(
                tk.END,
                f"{idx}. [{err.categoria}] Fila {err.fila}, Col {err.columna} | Lexema: {err.lexema}\n"
                f"   Descripción: {err.descripcion}\n\n"
            )
        txt.config(state=tk.DISABLED)

    def abrir_manual(self, nombre_pdf):
        if os.path.exists(nombre_pdf):
            webbrowser.open(f"file://{os.path.abspath(nombre_pdf)}")
        else:
            messagebox.showinfo(
                "Documentación",
                f"Coloca el archivo '{nombre_pdf}' en la carpeta raíz del proyecto para abrirlo desde aquí."
            )

    def mostrar_acerca_de(self):
        messagebox.showinfo(
            "Temas de Ayuda",
            f"Proyecto 1: Analizador Léxico en LSON\n"
            f"Curso: {CURSO}\n"
            f"Estudiante: {NOMBRE_ESTUDIANTE}\n"
            f"Carné: {CARNET}\n"
            f"Universidad de San Carlos de Guatemala - FIUSAC"
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = AplicacionLSON(root)
    root.mainloop()