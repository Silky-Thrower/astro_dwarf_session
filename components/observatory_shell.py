"""Decorative shared Observatory header. No device state or timers."""
from __future__ import annotations
from html import escape
from nicegui import ui
from components.i18n import get_language

_TITLES = {
    'session': ('Observatiesessie', 'Session Control', 'Session d’observation'),
    'programs': ("Programma’s", 'Programs', 'Programmes'),
    'explorer': ('Opnamen', 'Session Explorer', 'Explorateur de sessions'),
    'settings': ('Instellingen', 'Settings', 'Paramètres'),
    'pairing': ('Dwarf toevoegen', 'Pair Device', 'Ajouter un appareil'),
    'manual_config': ('Handmatige verbinding', 'Manual Connection', 'Connexion manuelle'),
    'sites': ('Observatielocaties', 'Observing Sites', 'Sites d’observation'),
    'logs': ('Logboeken', 'System Logs', 'Journaux'),
    'watch_dashboard': ('Live meekijken', 'Watch Dashboard', 'Suivi en direct'),
    'watch_device': ('Apparaat volgen', 'Watch Device', 'Suivi de l’appareil'),
}

def observatory_header(section: str) -> None:
    lang = {'nl': 0, 'en': 1, 'fr': 2}.get(get_language(), 1)
    title = escape(_TITLES[section][lang]) if section != 'dashboard' else escape({'nl': 'Mijn Dwarfs', 'en': 'My Dwarfs', 'fr': 'Mes Dwarfs'}.get(get_language(), 'My Dwarfs'))
    subtitle = {'nl': 'ASTRONOMISCH OBSERVATORIUM', 'en': 'ASTRONOMICAL OBSERVATORY', 'fr': 'OBSERVATOIRE ASTRONOMIQUE'}.get(get_language(), 'ASTRONOMICAL OBSERVATORY')
    home = {'nl': 'Overzicht', 'en': 'Home', 'fr': 'Accueil'}.get(get_language(), 'Home')
    nav = f'<nav class="obs6-nav"><a href="/">{escape(home)}</a></nav>' if section != 'dashboard' else ''
    ui.html(f"""<section class="obs6-shell obs7-shared-hero" aria-label="Astro Dwarf Observatory">
      <div class="obs6-art" aria-hidden="true"></div>
      <div class="obs6-copy obs12-brand-wrap">
        <div class="obs12-brand" role="img" aria-label="Dwarfium Lite">Dwarf<span>ium</span> Lite</div>
      </div>
      {nav}
    </section>""").classes('w-full obs6-header-host')
