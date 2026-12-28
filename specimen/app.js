// OpenBionicFade Specimen - Application Control
// This script only updates CSS font settings and text content.
// It never modifies individual DOM letters.

document.addEventListener('DOMContentLoaded', function() {
    // State
    let mode = 'full';          // 'full' | 'fadeonly' | 'fastonly' | 'base'
    let fadeAlpha = 50;        // slider value, 0-80 (%)
    let masterFade = true;     // checked: faded at slider alpha; unchecked: solid
    let fixationMode = 'prop'; // 'prop' (proportional) | 'first' (first letter) | 'off'

    // Cache references
    const fontSelect = document.getElementById('fontFamily');
    const fadeAlphaInput = document.getElementById('fadeAlpha');
    const fadeAlphaValue = document.getElementById('fadeAlphaValue');
    const masterFadeCheckbox = document.getElementById('masterFade');
    const fixModeSelect = document.getElementById('fixMode');
    const themeRadios = document.querySelectorAll('input[name="theme"]');
    const reducedMotionCheckbox = document.getElementById('reducedMotion');
    const inputPlain = document.getElementById('inputPlain');
    const inputShaped = document.getElementById('inputShaped');

    // Which effects does the selected mode have?
    function modeHasSilence() {
        return mode === 'full' || mode === 'fadeonly';
    }
    function modeHasFixation() {
        return mode === 'full' || mode === 'fastonly';
    }

    function apply() {
        const silenceOn = modeHasSilence();
        const fixOn = modeHasFixation();

        // CSS font-feature-settings requires quoted tags: "calt" 1 (not calt=1);
        // an unquoted value is invalid and Chrome silently drops the declaration.
        // Never enable "prop" and "fast" together: proportional wins.
        const features = [
            '"kern" 1', '"locl" 1', '"liga" 0', '"clig" 0',
            '"calt" ' + (silenceOn ? 1 : 0),
            '"prop" ' + (fixOn && fixationMode === 'prop' ? 1 : 0),
            '"fast" ' + (fixOn && fixationMode === 'first' ? 1 : 0),
        ];
        document.body.style.fontFeatureSettings = features.join(', ');
        document.body.dataset.mode = mode;

        // Fade is active only in silence modes with the master switch on;
        // otherwise silent letters render solid (alpha 1).
        const fadeActive = silenceOn && masterFade;
        const alpha = fadeActive ? fadeAlpha / 100 : 1;
        document.documentElement.style.setProperty('--fade-alpha', alpha);
        fadeAlphaInput.disabled = !fadeActive;
        applyPalette(alpha);
    }

    function applyPalette(alpha) {
        const dark = document.body.classList.contains('dark');
        const rgb = dark ? '224 224 224' : '30 30 30';
        const paletteName = dark ? '--openbionicfade-fade-dark' : '--openbionicfade-fade';
        const paletteCss =
            '@font-palette-values ' + paletteName + ' {\n' +
            "    font-family: 'OpenBionicFade';\n" +
            '    base-palette: 0;\n' +
            '    override-colors: 0 rgb(' + rgb + ' / ' + alpha + ');\n' +
            '}';

        let styleEl = document.getElementById('palette-styles');
        if (!styleEl) {
            styleEl = document.createElement('style');
            styleEl.id = 'palette-styles';
            document.head.appendChild(styleEl);
        }
        styleEl.textContent = paletteCss;
    }

    // Font family / mode select
    fontSelect.addEventListener('change', function() {
        mode = this.value;
        apply();
    });

    // Fade alpha slider
    fadeAlphaInput.addEventListener('input', function() {
        fadeAlpha = parseInt(this.value, 10);
        fadeAlphaValue.textContent = fadeAlpha + '%';
        apply();
    });

    // Master fade switch
    masterFadeCheckbox.addEventListener('change', function() {
        masterFade = this.checked;
        apply();
    });

    // Fixation mode: proportional | first letter | off
    fixModeSelect.addEventListener('change', function() {
        fixationMode = this.value;
        apply();
    });

    // Theme (classList only, so mode/fade state is never wiped)
    themeRadios.forEach(function(radio) {
        radio.addEventListener('change', function() {
            document.body.classList.toggle('dark', this.value === 'dark');
            document.body.classList.toggle('light', this.value === 'light');
            apply(); // palette colour depends on theme
        });
    });

    // Reduced motion
    reducedMotionCheckbox.addEventListener('change', function() {
        document.body.classList.toggle('reduced-motion', this.checked);
    });

    // Sync typed text into the shaped pane (same string; shaping is the font's job)
    inputPlain.addEventListener('input', function() {
        inputShaped.value = this.value;
    });

    // Initial state: sync control UI with the state variables, then apply.
    fixModeSelect.value = fixationMode;
    masterFadeCheckbox.checked = masterFade;
    document.body.classList.add('light');
    const defaultText = 'The quick brown fox jumps over the lazy dog. PATIENCE is a virtue. knight walk sign psychology.';
    inputPlain.value = defaultText;
    inputShaped.value = defaultText;
    apply();
});
