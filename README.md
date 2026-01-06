# 🎮 Treasure Hunt Game - Intelligence Artificielle

Un jeu de collecte de trésors avec intelligence artificielle basée sur l'algorithme A* et une Machine à États Finis.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Pygame](https://img.shields.io/badge/Pygame-2.0+-green.svg)

---

## 📖 À Propos du Projet

Ce projet a été développé dans le cadre du module **Programmation IA pour Jeux** pendant l'année universitaire 2025-2026.

### Objectif Principal
Créer un agent intelligent capable de naviguer dans un environnement dynamique contenant des obstacles statiques et mobiles, pour collecter des trésors tout en évitant les dangers.

---

## 🎯 Fonctionnalités

- **Grille 20×20** avec génération procédurale
- **Algorithme A*** pour pathfinding optimal
- **Machine à États Finis (FSM)** pour contrôle de l'IA
- **Système de coûts progressifs** (innovation principale)
- **4 niveaux de difficulté** (Facile, Moyen, Difficile, IA)
- **Guidage intelligent** avec schéma bleu (niveaux Facile/Moyen)

---

## 📊 Les Quatre Niveaux

| Niveau | Trésors | Temps | Guidage |
|--------|---------|-------|---------|
| 🌟 FACILE | 8 | 120s | ✅ Avec schéma bleu |
| ⚡ MOYEN | 12 | 90s | ✅ Avec schéma bleu |
| 🔥 DIFFICILE | 18 | 75s | ❌ Sans schéma |
| 🤖 IA Mode | 15 | 180s | 🤖 IA autonome |

---

## 🧠 Pourquoi A* et pas BFS ou Dijkstra?

### BFS (Breadth-First Search)
- Trouve le chemin le plus court en nombre de cases
- ❌ **Ne gère pas les coûts variables** (pièges = -5 points ignorés)
- **Verdict:** Inadapté pour un jeu avec pénalités

### Dijkstra
- Trouve le chemin optimal avec coûts
- ❌ **Pas d'heuristique** → Explore tout sans direction
- **Verdict:** Trop lent pour un jeu temps réel

### A* (Mon Choix)
- ✅ Optimal comme Dijkstra
- ✅ Rapide grâce à l'heuristique Manhattan
- ✅ Explore 3 à 5 fois moins de cases que Dijkstra
- **Verdict:** Parfait pour les jeux vidéo

---

## 📐 La Formule A*

**f(n) = g(n) + h(n)**

Où:
- **g(n)** : Coût réel depuis le départ
- **h(n)** : Distance de Manhattan = |x_but - x_actuel| + |y_but - y_actuel|
- **f(n)** : Priorité totale (plus petit = exploré en premier)

### Pourquoi Manhattan?
- Plus rapide à calculer (pas de racine carrée)
- Adaptée aux déplacements orthogonaux uniquement
- Admissible pour A* (ne surestime jamais)

---

## 💡 Innovation: Système de Coûts Progressifs

Au lieu de bloquer complètement les cases proches des ennemis, j'assigne des coûts progressifs:

| Distance | Coût | Comportement |
|----------|------|--------------|
| 0 cases | 999999 | Mort certaine |
| 1 case | 2000 | Très dangereux |
| 2 cases | 1000 | Dangereux |
| 3 cases | 400 | Risqué |
| 4 cases | 100 | Attention |
| 5 cases | 30 | Peu risqué |
| 6+ cases | 5 | Sûr |

**Avantages:**
- ✅ Trouve TOUJOURS un chemin
- ✅ Encourage l'évitement sans bloquer
- ✅ Adaptation dynamique aux ennemis mobiles

---

## 🤖 Machine à États Finis (FSM)

### État IDLE (Inactif)
- Scanne la grille pour trouver les trésors
- Calcule le chemin vers le trésor le plus proche avec A*
- **Transition:** Si chemin trouvé → MOVING

### État MOVING (En Mouvement)
- Suit le chemin calculé case par case
- Recalcule tous les 4 pas pour s'adapter
- **Transition:** Trésor collecté → IDLE

### État VICTORY
- Tous les trésors collectés
- État final

### État GAME_OVER
- 0 vies ou temps écoulé
- État final

---

## 🛠️ Technologies Utilisées

- **Python 3.8+** : Langage principal
- **Pygame 2.0+** : Affichage et événements
- **heapq** : File de priorité pour A*
- **random** : Génération procédurale
- **math** : Calculs de distance

---

## 📦 Installation

### Prérequis
- Python 3.8 ou supérieur
- pip

### Installation

1. Clonez le repository
2. Installez les dépendances:
`ash
pip install -r requirements.txt
`

3. Lancez le jeu:
`ash
python treasure_hunt.py
`

---

## 🎮 Contrôles

- **Flèches** : Déplacement (↑ ↓ ← →)
- **ESC** : Menu principal
- **R** : Recommencer

---

## 📊 Résultats et Performances

| Métrique | Résultat |
|----------|----------|
| FPS | 60 (stable) |
| Temps calcul A* | < 5ms |
| Taux de réussite IA | 100% |

---

## 🚧 Difficultés Rencontrées

### 1. Disparition du Guidage
**Problème:** Le schéma bleu disparaissait aléatoirement

**Solution:** Conservation de l'ancien chemin en fallback si aucun nouveau trouvé

### 2. Zones Interdites Trop Restrictives
**Problème:** Aucun chemin trouvé avec ennemis proches

**Solution:** Système de coûts progressifs

### 3. IA Répétitive
**Problème:** Respawn toujours au même endroit

**Solution:** Position de respawn aléatoire

### 4. Performance
**Problème:** Recalcul constant causait des lags

**Solution:** Limitation à 6 recalculs par seconde

---

## 🔮 Améliorations Futures

- Power-ups (vitesse, invincibilité)
- Système de scores
- Plus de biomes
- Mode multijoueur
- Apprentissage par renforcement

---

## 📄 Licence

MIT License

---

## 👤 Auteur

**Arije Bouraoui**
- Université: Ecole Polytechnique 
- Année: 2025-2026
- Module: AI Programming for games 



