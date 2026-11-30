"""CRM data routes: customers, commitments, conversation history and dashboard counters.

In production the platform gateway authenticates the person in front of the web app before a
request reaches here, so this subtree declares no app-level rule of its own.
"""

from fastapi import params

# This package names no URL segment of its own: ``customers/route.py`` is ``/api/crm/customers``.
segment = ""

# Explicit anonymous declaration: the gateway is the auth layer for these paths.
dependencies: tuple[params.Depends, ...] = ()
