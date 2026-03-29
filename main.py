from flask import Flask, request, jsonify, render_template

flask = Flask(__name__)


@flask.route('/')
def home():
    return render_template('home.html')

@flask.route('/absorption')
def absorption():
    return render_template('absorption.html')
@flask.route('/desorption')
def desorption():
    return render_template('desorption.html')
@flask.route('/Shemaprocede')
def Shemaprocede():
    return render_template('Shemaprocede.html')
@flask.route('/Coure')
def coure():
    return render_template('Explication.html')

@flask.route('/calculer-shema', methods=['POST'])
def calculer_shema():
    """
    Calcule les bilans matières et thermiques du schéma de procédé
    avec toutes les données d'entrée et sortie
    """
    try:
        data = request.json
        
        # ========== DONNÉES ABSORPTION ==========
        # Entrées gaz
        G_abs = float(data.get('G_abs', 150))           # Débit gaz (mol/h)
        y_abs_in = float(data.get('y_abs_in', 0.06))    # Composition entrée gaz (fraction)
        T_abs_g_in = float(data.get('T_abs_g_in', 35))  # Température gaz entrée (°C)
        P_abs = float(data.get('P_abs', 1.2))           # Pression absorption (bar)
        
        # Entrées solvant
        L_abs = float(data.get('L_abs', 200))           # Débit solvant (mol/h)
        T_abs_l_in = float(data.get('T_abs_l_in', 25))  # Température solvant entrée (°C)
        
        # Sortie gaz cible
        y_abs_out_target = float(data.get('y_abs_out_target', 0.008))  # Fraction cible sortie gaz
        
        # Constante Henry
        m = float(data.get('m', 0.5))
        
        # ========== DONNÉES DÉSORPTION ==========
        # Entrées liquide (chargé)
        L_des = float(data.get('L_des', 200))           # Débit liquide (mol/h)
        x_des_in = float(data.get('x_des_in', 0.025))   # Composition entrée liquide (fraction)
        T_des_l_in = float(data.get('T_des_l_in', 85))  # Température liquide entrée (°C)
        P_des = float(data.get('P_des', 1.0))           # Pression désorption (bar)
        
        # Entrées gaz de stripping
        G_des = float(data.get('G_des', 120))           # Débit gaz stripping (mol/h)
        T_des_g_in = float(data.get('T_des_g_in', 120)) # Température gaz entrée (°C)
        
        # Sortie liquide cible
        x_des_out_target = float(data.get('x_des_out_target', 0.002))  # Fraction cible sortie liquide
        
        # ========== CALCUL ABSORPTION ==========
        # Conversion en rapports molaires
        Y_in = y_abs_in / (1 - y_abs_in) if y_abs_in < 1 else 0
        Y_target = y_abs_out_target / (1 - y_abs_out_target) if y_abs_out_target < 1 else 0
        
        # Facteur d'absorption
        facteur_abs = (m * G_abs) / L_abs if L_abs > 0 else 0
        
        # Calcul étages
        etages_abs = []
        Y_actuel = Y_in
        n_abs = 0
        
        while Y_actuel > Y_target and n_abs < 50:
            n_abs += 1
            Y_suiv = Y_actuel / (1 + facteur_abs)
            X_sort = Y_suiv / m if m != 0 else 0
            
            etages_abs.append({
                "n": n_abs,
                "Y_in": round(Y_actuel, 6),
                "Y_out": round(Y_suiv, 6),
                "X_out": round(X_sort, 6)
            })
            Y_actuel = Y_suiv
        
        # Résultats absorption
        Y_out = Y_actuel
        y_out = Y_out / (1 + Y_out) if Y_out >= 0 else 0
        X_out_abs = etages_abs[-1]["X_out"] if etages_abs else 0
        x_out_abs = X_out_abs / (1 + X_out_abs) if X_out_abs >= 0 else 0
        rendement_abs = ((Y_in - Y_out) / Y_in * 100) if Y_in > 0 else 0
        
        # ========== CALCUL DÉSORPTION ==========
        # Conversion en rapports molaires
        X_in = x_des_in / (1 - x_des_in) if x_des_in < 1 else 0
        X_target = x_des_out_target / (1 - x_des_out_target) if x_des_out_target < 1 else 0
        
        # Facteur de désorption
        facteur_des = (m * G_des) / L_des if L_des > 0 else 0
        
        # Calcul étages
        etages_des = []
        X_actuel = X_in
        n_des = 0
        
        while X_actuel > X_target and n_des < 50:
            n_des += 1
            X_suiv = X_actuel / (1 + facteur_des)
            Y_sort = m * X_suiv
            
            etages_des.append({
                "n": n_des,
                "X_in": round(X_actuel, 6),
                "X_out": round(X_suiv, 6),
                "Y_out": round(Y_sort, 6)
            })
            X_actuel = X_suiv
        
        # Résultats désorption
        X_out_des = X_actuel
        x_out_des = X_out_des / (1 + X_out_des) if X_out_des >= 0 else 0
        Y_out_des = etages_des[-1]["Y_out"] if etages_des else 0
        rendement_des = ((X_in - X_out_des) / X_in * 100) if X_in > 0 else 0
        solute_recupere = G_des * Y_out_des
        
        # ========== CALCUL THERMIQUE ==========
        Cp_gaz = 35      # J/mol·K
        Cp_liquide = 75  # J/mol·K
        
        # Température sortie absorption
        flux_gaz_abs = G_abs * Cp_gaz
        flux_liquide_abs = L_abs * Cp_liquide
        
        T_abs_g_out = (T_abs_g_in * flux_gaz_abs * 0.7 + T_abs_l_in * flux_liquide_abs * 0.3) / (flux_gaz_abs * 0.7 + flux_liquide_abs * 0.3)
        T_abs_l_out = (T_abs_l_in * flux_liquide_abs * 0.8 + T_abs_g_in * flux_gaz_abs * 0.2) / (flux_liquide_abs * 0.8 + flux_gaz_abs * 0.2)
        
        # Température sortie désorption
        flux_gaz_des = G_des * Cp_gaz
        flux_liquide_des = L_des * Cp_liquide
        
        T_des_g_out = (T_des_g_in * flux_gaz_des * 0.8 + T_des_l_in * flux_liquide_des * 0.2) / (flux_gaz_des * 0.8 + flux_liquide_des * 0.2)
        T_des_l_out = (T_des_l_in * flux_liquide_des * 0.6 + T_des_g_in * flux_gaz_des * 0.4) / (flux_liquide_des * 0.6 + flux_gaz_des * 0.4)
        
        # ========== VÉRIFICATION DE COHÉRENCE ==========
        # Vérifie que le liquide sortant de l'absorption correspond à l'entrée désorption
        coherence = abs(x_out_abs - x_des_in) < 0.01 if x_out_abs > 0 else True
        
        # ========== RÉPONSE JSON ==========
        return jsonify({
            "success": True,
            "coherence": coherence,
            
            # Résultats absorption
            "absorption": {
                "n_etages": n_abs,
                "rendement": round(rendement_abs, 2),
                "Y_in": round(Y_in, 6),
                "Y_out": round(Y_out, 6),
                "y_in": round(y_abs_in, 6),
                "y_out": round(y_out, 6),
                "X_out": round(X_out_abs, 6),
                "x_out": round(x_out_abs, 6),
                "T_gaz_in": T_abs_g_in,
                "T_gaz_out": round(T_abs_g_out, 1),
                "T_liquide_in": T_abs_l_in,
                "T_liquide_out": round(T_abs_l_out, 1),
                "Pression": P_abs,
                "etages": etages_abs
            },
            
            # Résultats désorption
            "desorption": {
                "n_etages": n_des,
                "rendement": round(rendement_des, 2),
                "X_in": round(X_in, 6),
                "X_out": round(X_out_des, 6),
                "x_in": round(x_des_in, 6),
                "x_out": round(x_out_des, 6),
                "Y_out": round(Y_out_des, 6),
                "solute_recupere": round(solute_recupere, 2),
                "T_liquide_in": T_des_l_in,
                "T_liquide_out": round(T_des_l_out, 1),
                "T_gaz_in": T_des_g_in,
                "T_gaz_out": round(T_des_g_out, 1),
                "Pression": P_des,
                "etages": etages_des
            },
            
            # Bilan global
            "bilan_global": {
                "solvant_cycle": round(L_abs, 2),
                "gaz_traite": round(G_abs, 2),
                "solutes_absorbes": round(G_abs * (Y_in - Y_out), 2),
                "solutes_recuperes": round(solute_recupere, 2),
                "efficacite_globale": round((solute_recupere / (G_abs * Y_in) * 100) if Y_in > 0 else 0, 2)
            }
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@flask.route('/calculer-absorption', methods=['POST'])
def calculer_absorption():
        try:
            data = request.json
            gp = float(data.get('gp', 0))
            lp = float(data.get('lp', 0))
            y0_frac = float(data.get('y0', 0))
            m = float(data.get('m', 1))
            n_etages = int(data.get('n_etages', 3))
            
            if gp <= 0 or lp <= 0: raise ValueError("Débits positifs")
            Y0 = y0_frac / (1 - y0_frac) if y0_frac < 1 else 0
            rapport = (m * gp) / lp
            etages = []
            Y_actuel = Y0
            for i in range(1, n_etages+1):
                Y_suivant = Y_actuel / (1 + rapport)
                X_sortant = Y_suivant / m if m != 0 else 0
                etages.append({"n": i, "Y_in": round(Y_actuel,6), "Y_out": round(Y_suivant,6), "X_out": round(X_sortant,6)})
                Y_actuel = Y_suivant
            rendement = ((Y0 - Y_actuel) / Y0 * 100) if Y0 > 0 else 0
            # Courbe équilibre
            maxX = max([e["X_out"] for e in etages])*1.2 if etages else 0.1
            pts_equilibre = [{"x": round((maxX/20)*j,6), "y": round(m * (maxX/20)*j,6)} for j in range(21)]
            return jsonify({"success": True, "rendement": round(rendement,2), "etages": etages, "pts_equilibre": pts_equilibre, "Y0": round(Y0,6)})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})
    
# --- NOUVELLE SECTION : DÉSORPTION ---


@flask.route('/calculer-desorption', methods=['POST'])
def calculer_desorption():
    try:
        data = request.json
        gp = float(data.get('gp', 0))       # G' Gaz inerte (mol/h)
        lp = float(data.get('lp', 0))       # L' Liquide à désorber (mol/h)
        x0_frac = float(data.get('x0', 0))  # x entrant (fraction molaire)
        m = float(data.get('m', 1))         # Constante de Henry
        x_cible = float(data.get('x_target', 0.001))  # x voulu en sortie

        # 1. Conversion en Rapports Molaires
        X0 = x0_frac / (1 - x0_frac) if x0_frac < 1 else 0
        X_cible_rapport = x_cible / (1 - x_cible) if x_cible < 1 else 0
        
        # 2. Calcul des étages (méthode simplifiée)
        etages = []
        X_actuel = X0
        n = 0
        max_iterations = 50
        
        while X_actuel > X_cible_rapport and n < max_iterations:
            n += 1
            X_suivant = X_actuel / (1 + (m * gp / lp))
            Y_sortant = m * X_suivant
            
            etages.append({
                "n": n,
                "X_in": round(X_actuel, 6),
                "X_out": round(X_suivant, 6),
                "Y_out": round(Y_sortant, 6),
                "Y_in": 0  # Gaz entrant pur
            })
            X_actuel = X_suivant

        # 3. Points pour la courbe d'équilibre (Y = m·X)
        max_X_graph = max(X0, X_cible_rapport) * 1.2
        if max_X_graph <= 0:
            max_X_graph = 0.1
            
        pts_equilibre = []
        for j in range(51):
            X_pt = (max_X_graph / 50) * j
            Y_pt = m * X_pt
            pts_equilibre.append({"x": round(X_pt, 6), "y": round(Y_pt, 6)})

        # 4. DROITE OPÉRATOIRE : Y = (L'/G') * (X - X_cible)
        pente_operatoire = lp / gp
        operating_line = []
        for j in range(51):
            X_pt = X_cible_rapport + (max_X_graph - X_cible_rapport) * (j / 50)
            Y_pt = pente_operatoire * (X_pt - X_cible_rapport)
            if Y_pt >= 0:
                operating_line.append({"x": round(X_pt, 6), "y": round(Y_pt, 6)})

        # 5. MARCHES EN ESCALIER (construction McCabe-Thiele pour désorption)
        stair_steps = []
        if etages:
            # Point de départ: (X0, Y_in = 0)
            stair_steps.append({"x": round(X0, 6), "y": 0})
            
            for i, etage in enumerate(etages):
                # Ligne VERTICALE vers l'équilibre: (X_in, Y_in) -> (X_in, Y_out)
                stair_steps.append({"x": round(etage["X_in"], 6), "y": round(etage["Y_out"], 6)})
                # Ligne HORIZONTALE vers la droite opératoire: (X_in, Y_out) -> (X_out, Y_out)
                stair_steps.append({"x": round(etage["X_out"], 6), "y": round(etage["Y_out"], 6)})
                
                # Ligne verticale jusqu'à l'étage suivant (ou axe X)
                if i < len(etages) - 1:
                    stair_steps.append({"x": round(etage["X_out"], 6), "y": 0})
                else:
                    stair_steps.append({"x": round(etage["X_out"], 6), "y": 0})
        
        # 6. Points d'intersection des étages (pour meilleure visualisation)
        stage_points = []
        for etage in etages:
            stage_points.append({"x": round(etage["X_in"], 6), "y": round(etage["Y_out"], 6)})
            stage_points.append({"x": round(etage["X_out"], 6), "y": round(etage["Y_out"], 6)})

        # 7. Taux de récupération
        X_final = etages[-1]["X_out"] if etages else X0
        rendement = ((X0 - X_final) / X0 * 100) if X0 > 0 else 0

        return jsonify({
            "success": True,
            "n_calcule": n,
            "X0": round(X0, 6),
            "X_cible": round(X_cible_rapport, 6),
            "rendement": round(rendement, 2),
            "pente_operatoire": round(pente_operatoire, 3),
            "etages": etages,
            "pts_equilibre": pts_equilibre,
            "operating_line": operating_line,
            "stair_steps": stair_steps,
            "stage_points": stage_points
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)})



   
@flask.route('/calculer-procede-global', methods=['POST'])
def calculer_global():
  try:
        data = request.json
        # --- Paramètres Absorption ---
        abs_gp = float(data.get('abs_gp', 150))
        abs_lp = float(data.get('abs_lp', 200))
        abs_y0 = float(data.get('abs_y0', 0.06))
        abs_m = float(data.get('abs_m', 0.5))
        abs_y_target = float(data.get('abs_y_target', 0.005))
        
        # --- Paramètres Désorption ---
        des_gp = float(data.get('des_gp', 500))
        des_m = float(data.get('des_m', 2.0))
        des_x_target = float(data.get('des_x_target', 0.001))

        # --- Calcul Absorption ---
        Y_actuel = abs_y0 / (1 - abs_y0)
        Y_target = abs_y_target / (1 - abs_y_target)
        n_abs = 0
        abs_etages = []
        while Y_actuel > Y_target and n_abs < 50:
            n_abs += 1
            Y_suivant = Y_actuel / (1 + (abs_m * abs_gp / abs_lp))
            X_out = Y_suivant / abs_m
            abs_etages.append({"n": n_abs, "Y_in": Y_actuel, "Y_out": Y_suivant, "X_out": X_out})
            Y_actuel = Y_suivant
        
        # Le solvant riche (X_out final) de l'absorption devient l'entrée de la désorption
        x_riche = abs_etages[-1]["X_out"] if abs_etages else 0

        # --- Calcul Désorption ---
        X_actuel = x_riche
        X_target_des = des_x_target / (1 - des_x_target)
        n_des = 0
        des_etages = []
        while X_actuel > X_target_des and n_des < 50:
            n_des += 1
            X_suivant = X_actuel / (1 + (des_m * des_gp / abs_lp)) # On garde le même débit LP
            Y_out_des = des_m * X_suivant
            des_etages.append({"n": n_des, "X_in": X_actuel, "X_out": X_suivant, "Y_out": Y_out_des})
            X_actuel = X_suivant

        return jsonify({
            "success": True,
            "abs": {"n": n_abs, "y_final": Y_actuel/(1+Y_actuel), "x_riche": x_riche},
            "des": {"n": n_des, "x_pauvre": X_actuel/(1+X_actuel)},
            "rendement_global": round((abs_y0 - (Y_actuel/(1+Y_actuel)))/abs_y0 * 100, 2)
        })
  except Exception as e:
        return jsonify({"success": False, "error": str(e)})


if __name__ == '__main__':
    flask.run(debug=True)