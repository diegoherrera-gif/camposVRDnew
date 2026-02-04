from models import User

class LogicEngine:
    def process(self, user: User, survey_data: dict) -> dict:
        """
        Ejecuta los 4 Nodos de decisión.
        Retorna un diccionario con las 4 rutas asignadas.
        Combina datos del User (Zoho) y survey_data (VRD).
        """
        # Helper para extraer valor de survey o user de forma segura
        def get_val(key, default=None):
            return survey_data.get(key, default)

        # Normalización de booleanos (el frontend puede enviar true/false o strings)
        def is_true(val):
            return str(val).lower() in ('true', '1', 'yes', 'si')

        r1, j1 = self._node_1_psicosocial(user, survey_data, is_true)
        r2, j2 = self._node_2_tecnica(user, survey_data, is_true)
        r3, j3 = self._node_3_blanda(user, survey_data, is_true)
        r4, j4 = self._node_4_barreras(user, survey_data, is_true)

        results = {
            "ruta_psicosocial": {"nombre": r1, "justificacion": j1},
            "ruta_tecnica": {"nombre": r2, "justificacion": j2},
            "ruta_blanda": {"nombre": r3, "justificacion": j3},
            "ruta_barreras": {"nombre": r4, "justificacion": j4}
        }
        return results

    def _node_1_psicosocial(self, u: User, s: dict, is_true):
        # Datos fuente (mix de Zoho y VRD)
        victima_conflicto = is_true(s.get("b_victima")) or is_true(u.victima_trata) # Asumiendo victima_trata como proxy o dato zoho equivalente
        habitante_calle = is_true(s.get("b_calle"))
        violencia_genero = is_true(s.get("b_violencia_genero")) or is_true(u.victima_violencia_genero)
        
        migrante = is_true(s.get("b_migrante"))
        sexual_pago = is_true(s.get("b_sexual_pago"))
        lgbti = is_true(s.get("b_lgbti")) or is_true(u.lgbti_zoho)
        
        edad = u.edad if u.edad else 30 # Default safe
        primer_empleo = is_true(s.get("d_primer_empleo"))
        icbf = is_true(s.get("b_icbf"))
        nini = is_true(s.get("b_nini"))

        jefe_hogar = is_true(s.get("b_jefe_hogar")) or is_true(u.jefe_hogar_zoho)
        # Sisben: chequear varios campos
        sisben_a_b = False
        if u.grupo_sisben_a or (u.grupo_sisben_b and u.grupo_sisben_b.strip()):
             sisben_a_b = True
        if s.get("b_grupo_sisben") in ["A1 a A5", "B1 a B7"]:
             sisben_a_b = True

        # LOGICA
        # LOGICA
        if victima_conflicto or habitante_calle or violencia_genero:
            reasons = []
            if victima_conflicto: reasons.append("Víctima del conflicto")
            if habitante_calle: reasons.append("Habitante de calle")
            if violencia_genero: reasons.append("Víctima violencia género")
            return "Reestructuración de creencias y fortalecimiento de la autoconfianza", ", ".join(reasons)
        
        elif migrante or sexual_pago or lgbti:
            reasons = []
            if migrante: reasons.append("Población migrante")
            if sexual_pago: reasons.append("Actividades sexuales pagas")
            if lgbti: reasons.append("Población LGBTI")
            return "Fortalecimiento de Habilidades socioemocionales para la adaptación", ", ".join(reasons)
        
        elif edad < 25 or primer_empleo or icbf or nini:
            reasons = []
            if edad < 25: reasons.append("Joven (<25)")
            if primer_empleo: reasons.append("Primer empleo")
            if icbf: reasons.append("ICBF")
            if nini: reasons.append("NINI")
            return "Fortalecimiento del bienestar emocional y la resiliencia", ", ".join(reasons)
        
        elif jefe_hogar or sisben_a_b:
            reasons = []
            if jefe_hogar: reasons.append("Jefe de hogar")
            if sisben_a_b: reasons.append("Sisbén A/B")
            return "Fortalecimiento del proyecto de vida para la inserción laboral", ", ".join(reasons)
        
        else:
            return "Sensibilización en derechos laborales, seguridad social y condiciones", "Población general"

    def _node_2_tecnica(self, u: User, s: dict, is_true):
        nivel_edu = s.get("c_nivel_educativo", "Ninguno")
        comp_digital = int(s.get("c_competencia_digital", 1))
        interes_formacion = is_true(s.get("c_interes_formacion"))
        vendedor = is_true(s.get("b_vendedor"))
        exp_menor_8 = is_true(s.get("d_exp_menor_8"))
        primer_empleo = is_true(s.get("d_primer_empleo"))

        if nivel_edu in ["Ninguno", "Preescolar", "Básica Primaria (1-5)"] or comp_digital <= 2:
            return "Curso: Competencias digitales para el trabajo", f"Nivel educativo: {nivel_edu}, Comp. Digital: {comp_digital}"
        
        # Asumiendo Tecnico/Universitario como >= Tecnico
        es_superior = nivel_edu in ["Técnico", "Universitario", "Especialización", "Maestría", "Doctorado"]
        if es_superior and comp_digital >= 5:
            return "Curso: Herramientas de inteligencia artificial para el trabajo", "Educación Superior + Competencias Digitales Altas"
        
        if interes_formacion and vendedor:
            return "Curso: Atención al cliente y experiencia de servicio", "Vendedor informal con interés en formación"
        
        if exp_menor_8 or primer_empleo:
            return "Curso: Operación de contact center y atención telefónica", "Poca experiencia laboral o primer empleo"
        
        return "Curso: Asistencia administrativa operativa", "Perfil operativo general"

    def _node_3_blanda(self, u: User, s: dict, is_true):
        # Scores 1-6
        trabajo_equipo = int(s.get("c_trabajo_equipo", 6))
        comunicacion = int(s.get("c_comunicacion", 6))
        adaptabilidad = int(s.get("c_adaptabilidad", 6))
        toma_decisiones = int(s.get("c_toma_decisiones", 6))
        solucion_problemas = int(s.get("c_solucion_problemas", 6))
        
        migrante = is_true(s.get("b_migrante"))
        violencia = is_true(s.get("b_violencia_genero")) or is_true(u.victima_violencia_genero)

        if trabajo_equipo <= 3 or comunicacion <= 3:
            return "Curso: Comunicación efectiva y trabajo en equipo", f"Bajas habilidades sociales (Equipo: {trabajo_equipo}, Com: {comunicacion})"
        
        if adaptabilidad <= 3 or migrante:
            return "Curso: Resolución de problemas y adaptabilidad laboral", "Baja adaptabilidad o Migrante"
        
        if toma_decisiones <= 3 or solucion_problemas <= 3:
            return "Curso: Autogestión personal y autocontrol en el entorno laboral", "Dificultad en decisiones/resolución problemas"
        
        # Inteligencia emocional inferida (ej: si falla en varias) o si es victima
        if violencia: 
            return "Curso: Inteligencia emocional aplicada al trabajo", "Víctima de violencia"
        
        return "Curso: Organización del tiempo y cumplimiento laboral", "Fortalecimiento general"

    def _node_4_barreras(self, u: User, s: dict, is_true):
        # Sisben Logic
        sisben_grupo = s.get("b_grupo_sisben", "")
        # Check Zoho fields too
        is_sisben_a = "A1 a A5" in sisben_grupo or (u.grupo_sisben_a is not None)
        is_sisben_b = "B1 a B7" in sisben_grupo or (u.grupo_sisben_b is not None)
        is_sisben_c = "C1 a C9" in sisben_grupo or (u.grupo_sisben_c is not None)

        habitante_calle = is_true(s.get("b_calle"))
        victima_desplazada = is_true(s.get("b_victima")) # Asumiendo victima conflicto -> desplazada aprox

        joven = (u.edad and u.edad < 29)
        primer_empleo = is_true(s.get("d_primer_empleo"))
        
        migrante = is_true(s.get("b_migrante"))
        sexual_pago = is_true(s.get("b_sexual_pago"))
        lgbti = is_true(s.get("b_lgbti")) or is_true(u.lgbti_zoho)

        jefe_hogar = is_true(s.get("b_jefe_hogar")) or is_true(u.jefe_hogar_zoho)
        rural = is_true(s.get("b_campesino")) # Proxy de rural
        cuidador = is_true(s.get("b_cuidador"))
        discapacidad = is_true(s.get("b_discapacidad")) or is_true(u.discapacidad_zoho)

        if is_sisben_a or habitante_calle or victima_desplazada:
            reasons = []
            if is_sisben_a: reasons.append("Pobreza extrema (Sisbén A)")
            if habitante_calle: reasons.append("Habitante calle")
            if victima_desplazada: reasons.append("Víctima desplazamiento")
            return "Alimentación", ", ".join(reasons)
        
        if (is_sisben_b or is_sisben_c) and (joven or primer_empleo):
            return "Transporte", "Vulnerabilidad moderada (Sisbén B/C) + Joven/Primer empleo"
        
        if migrante or sexual_pago or lgbti or habitante_calle:
            return "Vestuario", "Población vulnerable (Migrante/LGBTI/Sexual Pago)"
        
        if jefe_hogar or rural or cuidador or discapacidad:
            return "Conectividad", "Brecha digital (Rural/Cuidador/Discapacidad/Jefe Hogar)"
            
        return "Conectividad / Transporte", "Apoyo general"
