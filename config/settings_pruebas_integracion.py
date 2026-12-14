"""Pruebas con la BD configurada en .env. Django crea una BD test_ independiente.
El usuario necesita permiso CREATEDB (PostgreSQL) o CREATE DATABASE (MySQL).
"""
from .settings import *  # noqa: F403
