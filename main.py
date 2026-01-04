import re
from collections import Counter

# ==========================================
# 0) Constantes & Prétraitement (FR)
# ==========================================
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def normalize(text: str) -> str:
    """
    - Majuscules
    - garde lettres + espaces
    - supprime accents (simple)
    """
    text = text.upper()
    text = re.sub(r"[^A-ZÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŸÆŒ\s'-]", " ", text)
    repl = {
        "À":"A","Â":"A","Ä":"A",
        "Ç":"C",
        "É":"E","È":"E","Ê":"E","Ë":"E",
        "Î":"I","Ï":"I",
        "Ô":"O","Ö":"O",
        "Ù":"U","Û":"U","Ü":"U",
        "Ÿ":"Y",
        "Æ":"AE","Œ":"OE",
    }
    for k, v in repl.items():
        text = text.replace(k, v)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def only_letters(text: str) -> str:
    return re.sub(r"[^A-Z]", "", text.upper())

# ==========================================
# 1) César (chiffrement/déchiffrement)
# ==========================================
def caesar_decrypt(ciphertext: str, shift: int) -> str:
    """
    shift: combien on recule (déchiffrement)
    """
    out = []
    for ch in ciphertext:
        if ch in ALPHABET:
            idx = (ALPHABET.index(ch) - shift) % 26
            out.append(ALPHABET[idx])
        else:
            out.append(ch)
    return "".join(out)

def caesar_encrypt(plaintext: str, shift: int) -> str:
    """
    chiffrement = avancer de shift
    """
    return caesar_decrypt(plaintext, -shift)

# ==========================================
# 2) Vigenère (chiffrement/déchiffrement)
# ==========================================
def vigenere_decrypt(ciphertext: str, key: str) -> str:
    out = []
    key = only_letters(key)
    if not key:
        return ciphertext
    key_idx = 0
    for ch in ciphertext:
        if ch in ALPHABET:
            k = ALPHABET.index(key[key_idx % len(key)])
            idx = (ALPHABET.index(ch) - k) % 26
            out.append(ALPHABET[idx])
            key_idx += 1
        else:
            out.append(ch)
    return "".join(out)

def vigenere_encrypt(plaintext: str, key: str) -> str:
    out = []
    key = only_letters(key)
    if not key:
        return plaintext
    key_idx = 0
    for ch in plaintext:
        if ch in ALPHABET:
            k = ALPHABET.index(key[key_idx % len(key)])
            idx = (ALPHABET.index(ch) + k) % 26
            out.append(ALPHABET[idx])
            key_idx += 1
        else:
            out.append(ch)
    return "".join(out)

# ==========================================
# 3) Scoring linguistique (FR) - "intelligence"
# ==========================================
FRENCH_COMMON_WORDS = {
    "LE","LA","LES","UN","UNE","DES","DU","DE","ET","EN","DANS","EST","SUR","QUE","QUI","POUR",
    "PAS","PLUS","AVEC","COMME","SON","SA","SES","AU","AUX","CE","CETTE","IL","ELLE","ON","NOUS",
    "VOUS","ILS","ELLES","JE","TU","ME","TE","SE","NE","MAIS","DONC","CAR","SI","QUAND","PAR",
    "A","L","D","J","C"
}

# Liste courte mais utile (on peut l'étendre)
FRENCH_TRIGRAMS = [
    "ENT","ION","QUE","LES","DES","EST","DAN","PAR","UNE","TIO","AIT","CON","ATI","MEN","PRO",
    "POU","SUR","EMA","RES","EDE"
]

def word_ratio_score(text: str) -> float:
    words = re.findall(r"[A-Z]{1,}", text.upper())
    if not words:
        return 0.0
    hits = sum(1 for w in words if w in FRENCH_COMMON_WORDS)
    return hits / len(words)

def trigram_score(text: str) -> float:
    s = only_letters(text)
    if len(s) < 12:
        return 0.0
    score = 0
    for tri in FRENCH_TRIGRAMS:
        score += s.count(tri)
    # normalisation simple
    return score / max(1, (len(s) / 50))

def final_score(text: str) -> float:
    # Bonus si le texte contient des espaces (souvent plus naturel)
    space_bonus = min(1.0, text.count(" ") / max(1, len(text) / 10))
    wr = word_ratio_score(text)
    tg = trigram_score(text)
    return 0.60 * tg + 0.30 * wr + 0.10 * space_bonus

# ==========================================
# 4) Auto-break César
# ==========================================
def break_caesar(ciphertext: str, top_k: int = 5):
    candidates = []
    for shift in range(26):
        pt = caesar_decrypt(ciphertext, shift)
        sc = final_score(pt)
        candidates.append(("CAESAR", sc, f"shift={shift}", pt))
    candidates.sort(reverse=True, key=lambda x: x[1])
    return candidates[:top_k]

# ==========================================
# 5) Outils pour Vigenère (IC + colonnes)
# ==========================================
def index_of_coincidence(text: str) -> float:
    s = only_letters(text)
    N = len(s)
    if N < 2:
        return 0.0
    freq = Counter(s)
    return sum(f*(f-1) for f in freq.values()) / (N*(N-1))

def split_columns(text: str, key_len: int):
    s = only_letters(text)
    cols = ['' for _ in range(key_len)]
    for i, ch in enumerate(s):
        cols[i % key_len] += ch
    return cols

def best_caesar_shift_for_column(col: str) -> int:
    best_sc, best_shift = -1, 0
    for shift in range(26):
        pt = caesar_decrypt(col, shift)
        sc = final_score(pt)
        if sc > best_sc:
            best_sc, best_shift = sc, shift
    return best_shift

# ==========================================
# 6) Auto-break Vigenère
# ==========================================
def break_vigenere(ciphertext: str, min_key_len=2, max_key_len=12, top_k=5):
    """
    Méthode simple:
    - Pour chaque longueur L, casser chaque colonne comme César (shift)
    - Construire clé
    - Déchiffrer texte complet
    - Scorer & classer
    """
    results = []
    for L in range(min_key_len, max_key_len + 1):
        cols = split_columns(ciphertext, L)
        key = ""
        for col in cols:
            shift = best_caesar_shift_for_column(col)
            key += ALPHABET[shift]
        pt = vigenere_decrypt(ciphertext, key)
        sc = final_score(pt)
        results.append(("VIGENERE", sc, f"key={key}", pt))
    results.sort(reverse=True, key=lambda x: x[1])
    return results[:top_k]

# ==========================================
# 7) Auto-detect: essaye César + Vigenère, choisit le meilleur
# ==========================================
def auto_detect_and_break(ciphertext: str, top_k_each=5):
    c1 = break_caesar(ciphertext, top_k=top_k_each)
    c2 = break_vigenere(ciphertext, top_k=top_k_each)
    allc = c1 + c2
    allc.sort(reverse=True, key=lambda x: x[1])
    return allc

# ==========================================
# 8) Demos internes
# ==========================================
def demo_caesar():
    print("\n=== DEMO (César) ===")
    plaintext = normalize("BONJOUR, CECI EST UN EXEMPLE DE MESSAGE EN FRANCAIS POUR TESTER LE DECHIFFREMENT.")
    shift = 7
    ct = caesar_encrypt(plaintext, shift)
    print("Plaintext  :", plaintext)
    print("Ciphertext :", ct)
    print("\nTop 5 solutions:")
    for i, (algo, sc, meta, pt) in enumerate(break_caesar(ct, top_k=5), start=1):
        print(f"{i}) {algo} | {meta} | score={sc:.3f}\n   {pt}\n")

def demo_vigenere():
    print("\n=== DEMO (Vigenère) ===")
    plaintext = normalize("LA CRYPTANALYSE AUTOMATIQUE PERMET DE COMPRENDRE LES CODES SECRETS")
    key = "CLE"
    ct = vigenere_encrypt(plaintext, key)
    print("Plaintext  :", plaintext)
    print("Key        :", key)
    print("Ciphertext :", ct)
    print("\nTop 5 solutions:")
    for i, (algo, sc, meta, pt) in enumerate(break_vigenere(ct, top_k=5), start=1):
        print(f"{i}) {algo} | {meta} | score={sc:.3f}\n   {pt}\n")

def demo_auto_detect():
    print("\n=== DEMO (Auto-detect César vs Vigenère) ===")
    pt1 = normalize("BONJOUR TOUT LE MONDE CE MESSAGE EST UN TEST POUR LA DETECTION AUTOMATIQUE")
    ct1 = caesar_encrypt(pt1, 11)
    print("\n--- Cas 1: message chiffré César ---")
    print("Ciphertext:", ct1)
    best = auto_detect_and_break(ct1, top_k_each=5)[:5]
    for i, (algo, sc, meta, pt) in enumerate(best, start=1):
        print(f"{i}) {algo} | {meta} | score={sc:.3f}\n   {pt}\n")

    pt2 = normalize("CECI EST UN AUTRE MESSAGE EN FRANCAIS POUR TESTER LA DETECTION DE VIGENERE")
    ct2 = vigenere_encrypt(pt2, "SECU")
    print("\n--- Cas 2: message chiffré Vigenère ---")
    print("Ciphertext:", ct2)
    best = auto_detect_and_break(ct2, top_k_each=5)[:5]
    for i, (algo, sc, meta, pt) in enumerate(best, start=1):
        print(f"{i}) {algo} | {meta} | score={sc:.3f}\n   {pt}\n")

# ==========================================
# 9) Main (menu)
# ==========================================
def main():
    print("==============================================")
    print(" Outil de Cryptanalyse Intelligente (FR) - P1-C1")
    print(" Hypothèses: César + Vigenère | Scoring linguistique | Top 5")
    print("==============================================\n")

    while True:
        print("Menu:")
        print("1) Demo César (auto-break)")
        print("2) Demo Vigenère (auto-break)")
        print("3) Demo Auto-detect (César vs Vigenère)")
        print("4) Entrer un ciphertext (auto-detect + résultats)")
        print("0) Quitter")
        choice = input("Choix: ").strip()

        if choice == "0":
            print("Bye 👋")
            break

        elif choice == "1":
            demo_caesar()

        elif choice == "2":
            demo_vigenere()

        elif choice == "3":
            demo_auto_detect()

        elif choice == "4":
            raw = input("\nColle ton ciphertext ici:\n> ")
            ct = normalize(raw)
            if len(only_letters(ct)) < 10:
                print("\n⚠️ Texte trop court: donne au moins 10-15 lettres pour un score fiable.\n")
                continue

            results = auto_detect_and_break(ct, top_k_each=5)[:5]
            print("\n=== Top 5 Résultats (Auto-detect) ===")
            for i, (algo, sc, meta, pt) in enumerate(results, start=1):
                print(f"{i}) {algo} | {meta} | score={sc:.3f}\n   {pt}\n")

            best_algo, best_sc, best_meta, best_pt = results[0]
            print(">>> Décision automatique:")
            print(f"Probablement: {best_algo} ({best_meta}) | score={best_sc:.3f}")
            print("Plaintext proposé:")
            print(best_pt)
            print()

        else:
            print("Choix invalide.\n")

if __name__ == "__main__":
    main()
