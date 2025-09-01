import os
import tkinter as tk
from tkinter import ttk
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class FuzzyAutoSystem:
    """
    Aplicación de escritorio con Tkinter que implementa un sistema de lógica difusa
    para el diagnóstico automotriz, usando membresías trapezoidales.
    """

    def __init__(self, root):
        self.root = root
        self.root.title("Sistema Difuso de Diagnóstico Automotriz Pro Max")
        self.root.geometry("1750x860")
        self.root.resizable(True, True)
        self.root.configure(bg="#ffffff")

        # --- Estilos ttk (ORIGINALES) ---
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TFrame", background="#ffffff")
        style.configure("TLabel", background="#ffffff", foreground="#333333", font=("Arial", 12))
        style.configure("TLabelframe", background="#ffffff", foreground="#2980b9", bordercolor="#2980b9", font=("Arial", 14, "bold"))
        style.configure("TLabelframe.Label", background="#ffffff", foreground="#2980b9", font=("Arial", 14, "bold"))
        style.configure("Diagnose.TButton", font=("Arial", 12, "bold"), padding=12, background="#27ae60", foreground="white", bordercolor="#27ae60")
        style.map("Diagnose.TButton", background=[('active', '#229954')])
        style.configure("TScale", background="#ffffff")

        # Banderas para evitar recursión durante inicialización/actualizaciones
        self.initializing = True
        self._updating_from_entry = False
        self._updating_from_slider = False

        # --- Configuración del Sistema Difuso (con trapmf) ---
        self._setup_fuzzy_system()

        # --- Crear la interfaz gráfica ---
        self._create_widgets()
        
        # --- Valores iniciales (después de crear widgets) ---
        self.temp_slider.set(60)
        self.presion_slider.set(50)
        # Asegurar que las entradas muestren los valores iniciales
        self.temp_var.set(f"{60:.1f}")
        self.presion_var.set(f"{50:.1f}")

        # Fin de inicialización
        self.initializing = False

        # --- Actualización inicial ---
        self.update_plots()
        
        # después de crear widgets / canvases
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)


    def _setup_fuzzy_system(self):
        """
        Define las variables difusas (Antecedentes y Consecuente) usando trapmf,
        y crea las reglas del sistema.
        """
        # Universos
        self.temperatura_motor = ctrl.Antecedent(np.arange(0, 121, 1), 'temperatura_motor')  # 0-120 °C
        self.presion_aceite = ctrl.Antecedent(np.arange(0, 101, 1), 'presion_aceite')       # 0-100 PSI
        self.accion_mecanico = ctrl.Consequent(np.arange(0, 101, 1), 'accion_mecanico')     # 0-100 (urgencia)

        # ---- Membresías trapezoidales para Temperatura ----
        self.temperatura_motor['frio'] = fuzz.trapmf(self.temperatura_motor.universe, [0, 0, 25, 60])
        self.temperatura_motor['normal'] = fuzz.trapmf(self.temperatura_motor.universe, [50, 70, 90, 110])
        self.temperatura_motor['caliente'] = fuzz.trapmf(self.temperatura_motor.universe, [90, 110, 120, 120])

        # ---- Membresías trapezoidales para Presión de Aceite ----
        self.presion_aceite['baja'] = fuzz.trapmf(self.presion_aceite.universe, [0, 0, 10, 35])
        self.presion_aceite['adecuada'] = fuzz.trapmf(self.presion_aceite.universe, [25, 45, 65, 85])
        self.presion_aceite['alta'] = fuzz.trapmf(self.presion_aceite.universe, [75, 90, 100, 100])

        # ---- Membresías trapezoidales para Acción del Mecánico (Salida) ----
        self.accion_mecanico['revision_rutina'] = fuzz.trapmf(self.accion_mecanico.universe, [0, 0, 20, 45])
        self.accion_mecanico['precaucion'] = fuzz.trapmf(self.accion_mecanico.universe, [35, 50, 65, 80])
        self.accion_mecanico['atencion_inmediata'] = fuzz.trapmf(self.accion_mecanico.universe, [70, 85, 100, 100])

        # Reglas difusas
        rule1 = ctrl.Rule(self.temperatura_motor['caliente'] | self.presion_aceite['baja'], self.accion_mecanico['atencion_inmediata'])
        rule2 = ctrl.Rule(self.temperatura_motor['normal'] & self.presion_aceite['adecuada'], self.accion_mecanico['revision_rutina'])
        rule3 = ctrl.Rule(self.temperatura_motor['frio'] | self.presion_aceite['alta'], self.accion_mecanico['precaucion'])

        # Sistema de control y simulación
        self.sistema_control = ctrl.ControlSystem([rule1, rule2, rule3])
        self.simulacion = ctrl.ControlSystemSimulation(self.sistema_control)

    def _create_widgets(self):
        """
        Construye la interfaz: labels+entry a la izquierda, sliders en el centro, gráficas abajo.
        Entradas numéricas usan fuente más grande para mejor legibilidad.
        """
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Título ---
        header_label = ttk.Label(main_frame, text="Diagnóstico Difuso de Automóvil", font=("Arial", 20, "bold"), foreground="#1abc9c")
        header_label.pack(pady=(0, 12))

        # --- Frame para Controles y Resultados ---
        controls_frame = ttk.LabelFrame(main_frame, text=" Controles y Diagnóstico ")
        controls_frame.pack(fill=tk.X, padx=5, pady=8)

        # Layout de 3 columnas: left (label+entry), center (slider), right (espacio)
        controls_frame.grid_columnconfigure(0, weight=0)
        controls_frame.grid_columnconfigure(1, weight=1)  # centro expandible
        controls_frame.grid_columnconfigure(2, weight=0)

        # ---------------- Temperatura en fila 0 ----------------
        temp_left = ttk.Frame(controls_frame)
        temp_left.grid(row=0, column=0, sticky="w", padx=(8, 4), pady=8)
        self.temp_label = ttk.Label(temp_left, text="Temperatura del Motor (°C):", font=("Arial", 12))
        self.temp_label.pack(side=tk.LEFT)
        self.temp_var = tk.StringVar()
        self.temp_entry = ttk.Entry(temp_left, textvariable=self.temp_var, width=8, font=("Arial", 12, "bold"))
        self.temp_entry.pack(side=tk.LEFT, padx=(8,0))
        self.temp_entry.bind("<Return>", self._on_temp_entry)
        self.temp_entry.bind("<FocusOut>", self._on_temp_entry)

        self.temp_slider = ttk.Scale(controls_frame, from_=0, to=120, orient=tk.HORIZONTAL, length=520, command=self._on_temp_slider)
        self.temp_slider.grid(row=0, column=1, sticky="ew", padx=6, pady=8)

        # ---------------- Presión en fila 1 ----------------
        pres_left = ttk.Frame(controls_frame)
        pres_left.grid(row=1, column=0, sticky="w", padx=(8,4), pady=8)
        self.presion_label = ttk.Label(pres_left, text="Presión de Aceite (PSI):", font=("Arial", 12))
        self.presion_label.pack(side=tk.LEFT)
        self.presion_var = tk.StringVar()
        self.presion_entry = ttk.Entry(pres_left, textvariable=self.presion_var, width=8, font=("Arial", 12, "bold"))
        self.presion_entry.pack(side=tk.LEFT, padx=(8,0))
        self.presion_entry.bind("<Return>", self._on_presion_entry)
        self.presion_entry.bind("<FocusOut>", self._on_presion_entry)

        self.presion_slider = ttk.Scale(controls_frame, from_=0, to=100, orient=tk.HORIZONTAL, length=520, command=self._on_presion_slider)
        self.presion_slider.grid(row=1, column=1, sticky="ew", padx=6, pady=8)

        # Resultado del diagnóstico (debajo, centrado)
        self.result_label = ttk.Label(controls_frame, text="Resultado: ", font=("Arial", 14, "bold"))
        self.result_label.grid(row=2, column=0, columnspan=3, pady=(10,6))

        # --- Frame para Gráficas ---
        plots_frame = ttk.Frame(main_frame)
        plots_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Gráfica de Temperatura
        self.fig_temp, self.ax_temp = plt.subplots(figsize=(5, 3.5), dpi=100)
        self.canvas_temp = FigureCanvasTkAgg(self.fig_temp, master=plots_frame)
        self.canvas_temp.get_tk_widget().pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Gráfica de Presión
        self.fig_presion, self.ax_presion = plt.subplots(figsize=(5, 3.5), dpi=100)
        self.canvas_presion = FigureCanvasTkAgg(self.fig_presion, master=plots_frame)
        self.canvas_presion.get_tk_widget().pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Gráfica de Acción (Salida)
        self.fig_accion, self.ax_accion = plt.subplots(figsize=(5, 3.5), dpi=100)
        self.canvas_accion = FigureCanvasTkAgg(self.fig_accion, master=plots_frame)
        self.canvas_accion.get_tk_widget().pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

    # ---------- Handlers de sliders ----------
    def _on_temp_slider(self, _=None):
        if self._updating_from_entry or getattr(self, "initializing", False):
            return
        self._updating_from_slider = True
        val = float(self.temp_slider.get())
        # Actualizar entry y label (entry tiene fuente más grande)
        self.temp_var.set(f"{val:.1f}")
        # Mantener etiqueta estática (la entrada muestra el valor)
        self.update_plots()
        self._updating_from_slider = False

    def _on_presion_slider(self, _=None):
        if self._updating_from_entry or getattr(self, "initializing", False):
            return
        self._updating_from_slider = True
        val = float(self.presion_slider.get())
        self.presion_var.set(f"{val:.1f}")
        self.update_plots()
        self._updating_from_slider = False

    # ---------- Handlers de entradas numéricas ----------
    def _on_temp_entry(self, event=None):
        if self._updating_from_slider or getattr(self, "initializing", False):
            return
        self._updating_from_entry = True
        txt = self.temp_var.get().strip()
        try:
            val = float(txt)
        except ValueError:
            val = float(self.temp_slider.get())
        val = max(0.0, min(120.0, val))
        self.temp_slider.set(val)
        self.temp_var.set(f"{val:.1f}")
        self.update_plots()
        self._updating_from_entry = False

    def _on_presion_entry(self, event=None):
        if self._updating_from_slider or getattr(self, "initializing", False):
            return
        self._updating_from_entry = True
        txt = self.presion_var.get().strip()
        try:
            val = float(txt)
        except ValueError:
            val = float(self.presion_slider.get())
        val = max(0.0, min(100.0, val))
        self.presion_slider.set(val)
        self.presion_var.set(f"{val:.1f}")
        self.update_plots()
        self._updating_from_entry = False

    def on_closing(self):
        """Cerrar ventanas y forzar la terminación del proceso para evitar que quede ejecutándose."""
        try:
            # destruir widgets tk de los canvases si existen
            if hasattr(self, 'canvas_temp'):
                self.canvas_temp.get_tk_widget().destroy()
            if hasattr(self, 'canvas_presion'):
                self.canvas_presion.get_tk_widget().destroy()
            if hasattr(self, 'canvas_accion'):
                self.canvas_accion.get_tk_widget().destroy()
        except Exception:
            pass

        try:
            # cerrar todas las figuras de matplotlib (detiene timers internos)
            plt.close('all')
        except Exception:
            pass

        try:
            # destruir la ventana principal
            self.root.destroy()
        except Exception:
            pass

        # forzar salida del proceso (salida inmediata)
        os._exit(0)

    def update_plots(self):
        """
        Calcula el resultado difuso y actualiza todas las gráficas (temperatura, presión y salida).
        """
        # Comprobaciones defensivas
        if not hasattr(self, "ax_temp") or not hasattr(self, "ax_presion") or not hasattr(self, "ax_accion"):
            return

        # Obtener valores desde sliders (fuente de la verdad)
        temp_val = float(self.temp_slider.get())
        presion_val = float(self.presion_slider.get())

        # Pasar entradas al sistema de control
        self.simulacion.input['temperatura_motor'] = float(temp_val)
        self.simulacion.input['presion_aceite'] = float(presion_val)

        # Computar el resultado (defuzzificación)
        try:
            self.simulacion.compute()
            resultado = float(self.simulacion.output['accion_mecanico'])
        except Exception:
            resultado = 0.0

        # Interpretar resultado
        if resultado <= 40:
            diagnostico = "Revisión de Rutina"
        elif resultado <= 70:
            diagnostico = "Precaución, revisar pronto"
        else:
            diagnostico = "¡Atención Inmediata Requerida!"
            
        self.result_label.config(text=f"Resultado: {resultado:.2f} - Diagnóstico: {diagnostico}")

        # --- Actualizar Gráfica de Temperatura ---
        self.ax_temp.clear()
        for term_name, term in self.temperatura_motor.terms.items():
            self.ax_temp.plot(self.temperatura_motor.universe, term.mf, label=term_name)
        self.ax_temp.axvline(x=temp_val, linestyle='--', label=f'Valor: {temp_val:.1f}')
        self.ax_temp.set_title('Temperatura del Motor')
        self.ax_temp.set_xlabel('Grados Celsius (°C)')
        self.ax_temp.set_ylabel('Membresía')
        self.ax_temp.legend()
        self.fig_temp.tight_layout()
        self.canvas_temp.draw()

        # --- Actualizar Gráfica de Presión ---
        self.ax_presion.clear()
        for term_name, term in self.presion_aceite.terms.items():
            self.ax_presion.plot(self.presion_aceite.universe, term.mf, label=term_name)
        self.ax_presion.axvline(x=presion_val, linestyle='--', label=f'Valor: {presion_val:.1f}')
        self.ax_presion.set_title('Presión de Aceite')
        self.ax_presion.set_xlabel('PSI')
        self.ax_presion.set_ylabel('Membresía')
        self.ax_presion.legend()
        self.fig_presion.tight_layout()
        self.canvas_presion.draw()
        
        # --- Actualizar Gráfica de Acción (Salida con Defuzzificación) ---
        self.ax_accion.clear()
        
        # Dibujar las funciones de membresía originales (trapezoidales)
        for term_name, term in self.accion_mecanico.terms.items():
            self.ax_accion.plot(self.accion_mecanico.universe, term.mf, label=term_name)
        
        # Obtener la membresía agregada usando el API del consequent
        try:
            ups_universe, aggregated, term_mfs = self.accion_mecanico.find_memberships()
        except Exception:
            ups_universe = self.accion_mecanico.universe
            aggregated = np.zeros_like(ups_universe)

        # Rellenar el área bajo la curva agregada (usar ups_universe)
        self.ax_accion.fill_between(ups_universe, 0, aggregated, facecolor='indigo', alpha=0.4, label='Agregación')

        # Dibujar la línea de defuzzificación
        self.ax_accion.axvline(x=resultado, linestyle='--', label=f'Resultado: {resultado:.2f}')
        
        self.ax_accion.set_title('Acción del Mecánico (Defuzzificación)')
        self.ax_accion.set_xlabel('Nivel de Urgencia')
        self.ax_accion.set_ylabel('Membresía')
        self.ax_accion.legend()
        self.fig_accion.tight_layout()
        self.canvas_accion.draw()


# --- Punto de entrada de la aplicación ---
if __name__ == "__main__":
    root = tk.Tk()
    app = FuzzyAutoSystem(root)
    root.mainloop()
