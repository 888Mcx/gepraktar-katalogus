// Termékkép-váltó a termékoldalon. A csúsztatást mobilon a CSS (scroll-snap) végzi,
// ez a kis script csak a nyilakat, a pontokat és a billentyűzet nyilait kezeli.
(function () {
    'use strict';

    document.querySelectorAll('[data-galeria]').forEach(function (galeria) {
        var sav = galeria.querySelector('[data-galeria-sav]');
        var diak = galeria.querySelectorAll('[data-galeria-dia]');
        var pontok = galeria.querySelectorAll('[data-galeria-pont]');
        var elozo = galeria.querySelector('[data-galeria-elozo]');
        var kovetkezo = galeria.querySelector('[data-galeria-kovetkezo]');
        if (!sav || diak.length < 2) { return; }

        function aktualis() {
            return Math.round(sav.scrollLeft / sav.clientWidth);
        }

        function ugras(index) {
            index = Math.max(0, Math.min(diak.length - 1, index));
            var cel = index * sav.clientWidth;
            if (sav.scrollTo) {
                try {
                    sav.scrollTo({ left: cel, behavior: 'smooth' });
                    return;
                } catch (e) { /* régi böngésző */ }
            }
            sav.scrollLeft = cel;
        }

        function pontokFrissitese() {
            var i = aktualis();
            pontok.forEach(function (pont, j) {
                pont.classList.toggle('aktiv', j === i);
                pont.setAttribute('aria-current', j === i ? 'true' : 'false');
            });
        }

        if (elozo) { elozo.addEventListener('click', function () { ugras(aktualis() - 1); }); }
        if (kovetkezo) { kovetkezo.addEventListener('click', function () { ugras(aktualis() + 1); }); }
        pontok.forEach(function (pont) {
            pont.addEventListener('click', function () {
                ugras(parseInt(pont.getAttribute('data-galeria-pont'), 10));
            });
        });

        var varakozik = false;
        sav.addEventListener('scroll', function () {
            if (varakozik) { return; }
            varakozik = true;
            window.requestAnimationFrame(function () { pontokFrissitese(); varakozik = false; });
        });

        // Billentyűzet: balra / jobbra nyíl, ha a képváltón (vagy benne) van a fókusz
        galeria.addEventListener('keydown', function (e) {
            if (e.key === 'ArrowLeft') { e.preventDefault(); ugras(aktualis() - 1); }
            if (e.key === 'ArrowRight') { e.preventDefault(); ugras(aktualis() + 1); }
        });

        pontokFrissitese();
    });
}());
