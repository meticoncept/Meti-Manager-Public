document.addEventListener('DOMContentLoaded', function() {
    const dropZone = document.getElementById('drop-zone-eid');
    if (!dropZone) return;

    // --- GESTION VISUELLE ---
    ['dragenter', 'dragover'].forEach(evt => {
        dropZone.addEventListener(evt, (e) => {
            e.preventDefault(); e.stopPropagation();
            dropZone.classList.add('bg-blue-100', 'border-blue-500');
        }, false);
    });

    ['dragleave', 'drop'].forEach(evt => {
        dropZone.addEventListener(evt, (e) => {
            e.preventDefault(); e.stopPropagation();
            dropZone.classList.remove('bg-blue-100', 'border-blue-500');
        }, false);
    });

    dropZone.addEventListener('drop', handleDrop, false);

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) handleFile(files[0]);
    }

    function handleFile(file) {
        console.log("📂 Analyse fichier :", file.name);
        
        JSZip.loadAsync(file)
            .then(zip => {
                console.log("✅ ZIP détecté.");
                traiterZip(zip);
            })
            .catch(() => {
                console.log("ℹ️ Lecture Texte (XML/JSON)...");
                const reader = new FileReader();
                reader.onload = (e) => analyserContenuBrut(e.target.result);
                reader.readAsText(file);
            });
    }

    function traiterZip(zip) {
        const p1 = zip.file("identity.xml") ? zip.file("identity.xml").async("string") : Promise.resolve("");
        const p2 = zip.file("address.xml") ? zip.file("address.xml").async("string") : Promise.resolve("");
        const p3 = zip.file("photo.jpg") ? zip.file("photo.jpg").async("base64") : Promise.resolve(null);

        Promise.all([p1, p2, p3]).then(results => {
            const data = extraireDonnees(results[0] + "\n" + results[1]);
            if (results[2]) data.photo_base64 = results[2];
            remplirFormulaire(data);
        });
    }

    function analyserContenuBrut(text) {
        if (text.trim().startsWith('{')) {
            try { return remplirFormulaire(JSON.parse(text)); } catch(e) {}
        }
        const data = extraireDonnees(text);
        remplirFormulaire(data);
    }

    // --- MOTEUR D'EXTRACTION AVEC FILTRE INTELLIGENT ---
    function extraireDonnees(text) {
        const data = {};

        // 1. REGISTRE NATIONAL
        const rnRegex = /\b(\d{2})[\.]?(\d{2})[\.]?(\d{2})[\-.]?(\d{3})[\.]?(\d{2})\b/;
        const rnMatch = text.match(rnRegex);
        if (rnMatch) {
            data.registre_national = rnMatch[0].replace(/[^0-9]/g, ''); 
            data.date_naissance_raw = `19${rnMatch[1]}-${rnMatch[2]}-${rnMatch[3]}`; 
        }

        // 2. NUMERO DE CARTE
        const cardRegex = /\b(\d{3})[-.\s]?(\d{7})[-.\s]?(\d{2})\b/;
        const cardMatch = text.match(cardRegex);
        if (cardMatch) data.card_number = `${cardMatch[1]}-${cardMatch[2]}-${cardMatch[3]}`;

        // 3. DATES DE VALIDITÉ
        // Cherche <date_begin> ou <validity_begin>
        const beginRegex = /<(?:date_begin|validity_begin|begin)[^>]*>([^<]+)<\//i;
        const endRegex = /<(?:date_end|validity_end|end)[^>]*>([^<]+)<\//i;
        
        const beginMatch = text.match(beginRegex);
        const endMatch = text.match(endRegex);

        if (beginMatch) data.validity_begin = beginMatch[1];
        if (endMatch) data.validity_end = endMatch[1];

        // 4. SI PAS DE BALISES -> RECHERCHE BRUTE INTELLIGENTE
        if (!data.validity_end) {
            // Regex pour trouver YYYY-MM-DD, DD.MM.YYYY ou YYYYMMDD
            const potentialDates = text.match(/\b(\d{4}[-.]\d{2}[-.]\d{2})|(\d{2}[-.]\d{2}[-.]\d{4})|(\d{8})\b/g) || [];
            
            // FILTRE ET NETTOYAGE
            const validDates = [];
            potentialDates.forEach(dStr => {
                let yyyymmdd = "";
                
                // Normalisation en YYYYMMDD pour comparer
                if (dStr.match(/^\d{8}$/)) {
                    yyyymmdd = dStr;
                } else {
                    // Cas avec séparateurs
                    const parts = dStr.split(/[-.]/);
                    if (parts[0].length === 4) yyyymmdd = parts[0] + parts[1] + parts[2]; // YYYY-MM-DD
                    else yyyymmdd = parts[2] + parts[1] + parts[0]; // DD-MM-YYYY
                }

                const year = parseInt(yyyymmdd.substring(0, 4));
                // On garde seulement si l'année est réaliste (ex: entre 2000 et 2040 pour une validité)
                // Et on évite de reprendre la date de naissance ou le RN
                if (year >= 2000 && year <= 2050 && !dStr.includes(data.registre_national?.substring(0,6))) {
                    validDates.push(yyyymmdd); // On stocke la version normalisée pour trier
                }
            });

            if (validDates.length > 0) {
                // Tri pour trouver la plus grande date (Expiration)
                validDates.sort(); // Tri alphabétique sur YYYYMMDD marche très bien
                
                const maxDate = validDates[validDates.length - 1]; // La dernière = Expiration
                const minDate = validDates[0]; // La première = Émission
                
                data.validity_end = maxDate; 
                // Si on a plus d'une date valide, la plus petite est sans doute l'émission
                if (validDates.length > 1) {
                    data.validity_begin = minDate;
                }
            }
        }

        // 5. IDENTITE & ADRESSE
        data.nom = findTag(text, /<(?:name|nom)[^>]*>([^<]+)<\//i);
        data.prenom = findTag(text, /<(?:firstname|prenom)[^>]*>([^<]+)<\//i);
        data.rue = findTag(text, /<(?:street|rue|address)[^>]*>([^<]+)<\//i);
        data.zip = findTag(text, /<(?:zip|code|postal)[^>]*>(\d{4})<\//i);
        data.city = findTag(text, /<(?:municipality|city|ville)[^>]*>([^<]+)<\//i);

        return data;
    }

    function findTag(text, regex) {
        const match = text.match(regex);
        return match ? match[1] : "";
    }

    // --- REMPLISSAGE ---
    function remplirFormulaire(data) {
        console.log("Données Finales :", data);

        const mapping = {
            'id_nom': data.nom,
            'id_prenom': data.prenom,
            'id_rue': data.rue,
            'id_code_postal': data.zip,
            'id_ville': data.city,
            'id_pays': 'Belgique',
            'id_registre_national': data.registre_national, 
            'id_carte_identite_numero': data.card_number
        };

        for (const [id, value] of Object.entries(mapping)) {
            const field = document.getElementById(id);
            if (field && value) {
                field.value = value.trim();
                field.classList.add('bg-green-50');
            }
        }

        // Dates
        if (data.date_naissance_raw) setDateFormat('id_date_naissance', data.date_naissance_raw);
        if (data.validity_begin) setDateFormat('id_carte_validite_debut', data.validity_begin);
        if (data.validity_end) setDateFormat('id_carte_validite_fin', data.validity_end);

        // Photo
        if (data.photo_base64) {
            document.getElementById('eid-photo-preview').src = "data:image/jpeg;base64," + data.photo_base64;
            document.getElementById('eid-photo-preview').classList.remove('hidden');
            document.getElementById('photo-placeholder-text').style.display = 'none';
        }

        // Feedback
        const dz = document.getElementById('drop-zone-eid');
        dz.classList.add('ring-4', 'ring-green-400');
        setTimeout(() => dz.classList.remove('ring-4', 'ring-green-400'), 1000);
    }

    function setDateFormat(fieldId, dateString) {
        const field = document.getElementById(fieldId);
        if (!field || !dateString) return;
        let d = dateString.trim();

        // Gestion format collé YYYYMMDD
        if (d.match(/^\d{8}$/)) {
            d = `${d.substring(0,4)}-${d.substring(4,6)}-${d.substring(6,8)}`;
        }
        // Gestion format YYYY-MM-DD
        else if (d.match(/^\d{4}[-.]\d{2}[-.]\d{2}$/)) {
            d = d.replace(/\./g, '-');
        }
        // Gestion format DD.MM.YYYY
        else if (d.match(/^\d{2}[-.]\d{2}[-.]\d{4}$/)) {
            let p = d.split(/[-.]/);
            d = `${p[2]}-${p[1]}-${p[0]}`;
        }

        field.value = d;
        field.classList.add('bg-green-50');
    }
});