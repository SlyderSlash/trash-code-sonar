"""Fonctions utilitaires : concentre volontairement les 'code smells' (mauvaise qualite)."""
import os, sys, json  # smell: imports multiples sur une ligne + imports inutilises
import re


# smell: complexite cognitive elevee, nombres magiques, imbrication profonde
def compute_discount(amount, kind):
    if amount > 0:
        if kind == "normal":
            if amount > 100:
                if amount > 500:
                    if amount > 1000:
                        return amount * 0.7
                    else:
                        return amount * 0.8
                else:
                    return amount * 0.9
            else:
                return amount * 0.95
        elif kind == "vip":
            if amount > 100:
                if amount > 500:
                    return amount * 0.6
                else:
                    return amount * 0.75
            else:
                return amount * 0.85
        elif kind == "employee":
            return amount * 0.5
        else:
            return amount
    else:
        return 0


# smell: duplication quasi identique de compute_discount (Sonar: S4144 / duplication)
def compute_discount_vip(amount, kind):
    if amount > 0:
        if kind == "normal":
            if amount > 100:
                if amount > 500:
                    if amount > 1000:
                        return amount * 0.7
                    else:
                        return amount * 0.8
                else:
                    return amount * 0.9
            else:
                return amount * 0.95
        elif kind == "vip":
            if amount > 100:
                if amount > 500:
                    return amount * 0.6
                else:
                    return amount * 0.75
            else:
                return amount * 0.85
        elif kind == "employee":
            return amount * 0.5
        else:
            return amount
    else:
        return 0


# smell: trop de parametres, noms cryptiques, variables inutilisees, comparaison a None
def format_user(n, a, r, x=None, y=None, z=None, w=None, unused=None):
    tmp = 1
    tmp2 = 2
    result = ""
    if n == None:
        n = "inconnu"
    if a == None:
        a = "0"
    if r == None:
        r = "user"
    if r == "admin" or r == "root" or r == "superuser" or r == "administrator":
        result = "<b>" + n + "</b>"
    else:
        result = n
    return result + " (" + a + " ans)"


# smell: code mort, code commente, TODO, return identique dans les 2 branches
def legacy_report(a, b, c):
    # TODO: refaire ce truc un jour
    # old_value = int(a) + int(b)
    # print("debug", old_value)
    if a:
        return "rapport:" + str(b)
    else:
        return "rapport:" + str(b)


def never_called():
    x = 10
    x = 20
    return


def empty_function():
    pass


def always_true(value):
    if value == value:  # smell: comparaison identique (Sonar: S1764)
        return True
    return True


# VULN: regex vulnerable au ReDoS (Sonar: S5852)
EVIL_REGEX = re.compile(r"^(a+)+$")


def is_valid(text):
    return EVIL_REGEX.match(text) is not None
