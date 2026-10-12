'use strict';
const $ = id => document.getElementById(id);
const files = {kicad:null, brd:null};
let busy = false;
let revision = 0;
const showError = message => { $('error').textContent = message; $('error').hidden = false; };
function invalidate() {
  revision++;
  $('results').hidden = true;
  $('error').hidden = true;
}
function busyState(value) {
  busy = value;
  $('submit').disabled = value;
  $('example').disabled = value;
  $('activity').hidden = !value;
  $('submit').textContent = value ? 'Vérification en cours…' : 'Vérifier et générer →';
}
function setFile(kind, file) {
  invalidate();
  files[kind] = file;
  $(kind+'-name').textContent = file ? file.name : 'Choisir un fichier ou le déposer ici';
  $(kind+'-zone').classList.toggle('selected', Boolean(file));
}
for (const kind of ['kicad','brd']) {
  $(kind).addEventListener('change', () => setFile(kind, $(kind).files[0] || null));
  const zone = $(kind+'-zone');
  zone.addEventListener('dragover', event => {event.preventDefault(); zone.classList.add('dragging');});
  zone.addEventListener('dragleave', () => zone.classList.remove('dragging'));
  zone.addEventListener('drop', event => {
    event.preventDefault(); zone.classList.remove('dragging');
    $(kind).value = ''; setFile(kind, event.dataTransfer.files[0] || null);
  });
}
document.querySelectorAll('#project-name, #via-policy, #preserve-mask, input[name=action]').forEach(element => element.addEventListener('input',invalidate));
function readFile(file) {
  if (file.data !== undefined) return Promise.resolve(file);
  return new Promise((resolve,reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error('Impossible de lire '+file.name));
    reader.onload = () => resolve({name:file.name, data:String(reader.result).split(',')[1]});
    reader.readAsDataURL(file);
  });
}
async function responseJSON(response) {
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || 'Le serveur a refusé la demande.');
  return body;
}
$('example').addEventListener('click', async () => {
  if (busy) return;
  invalidate(); busyState(true);
  $('activity-text').textContent = 'Chargement des deux cartes d’exemple…';
  try {
    const data = await responseJSON(await fetch('/api/example'));
    for (const kind of ['kicad','brd']) { $(kind).value=''; setFile(kind,data[kind]); }
    $('project-name').value = 'cube_pcb1';
  } catch (error) {showError(error.message);} finally {busyState(false);}
});
function metric(value, label) {
  const box = document.createElement('div'); box.className='metric';
  const number = document.createElement('strong'); number.textContent = value;
  const text = document.createElement('span'); text.textContent = label;
  box.append(number,text); return box;
}
function render(result) {
  const r = result.report;
  $('result-title').textContent = result.name+' · prêt à télécharger';
  $('result-action').textContent = r.options.prepare_only ? 'Lanceur configuré pour générer le .scr sans l’exécuter.' : 'Lanceur configuré pour générer puis appliquer le routage dans Fusion.';
  $('metrics').replaceChildren(metric(r.segments_kicad,'segments de piste'),metric(r.vias_kicad,'vias traversants'),metric(r.replaced_nets.length,'nets à remplacer'),metric(r.pads_checked,'pads comparés'));
  $('coordinates').textContent = 'X Fusion = '+r.transform.x_fusion+' mm\nY Fusion = '+r.transform.y_fusion+' mm';
  const mapping = Object.entries(r.net_name_mapping);
  $('net-map').textContent = mapping.length ? 'Notation des nets : '+mapping.map(([a,b])=>a+' → '+b).join(', ') : 'Noms de nets identiques entre les deux cartes.';
  $('nets').textContent = r.replaced_nets.join(' · ');
  const warningBox = $('warnings'); warningBox.replaceChildren();
  const missing = r.via_fabrication_flags_not_transferred;
  warningBox.hidden = missing.length === 0;
  if (missing.length) {
    const title = document.createElement('strong'); title.textContent = missing.length+' via(s) : options de fabrication non transférées';
    const text = document.createElement('span'); text.textContent = 'Le cuivre et le perçage sont conservés. Les options filling / capping doivent être traitées séparément.';
    const list = document.createElement('ul');
    for (const via of missing) {const li=document.createElement('li');li.textContent=via.net+' — X '+via.at[0]+' mm, Y '+via.at[1]+' mm';list.append(li);}
    warningBox.append(title,text,list);
  }
  $('download-zip').href = result.downloads['livrables.zip'];
  $('downloads').replaceChildren();
  const labels = {[r.ulp_filename]:'Lanceur Fusion .ulp','rapport_conversion.json':'Rapport de conversion','verification_script.json':'Vérification','README.md':'Mode d’emploi'};
  for (const [file,label] of Object.entries(labels)) {
    const link=document.createElement('a');link.href=result.downloads[file];link.download=file;link.textContent=label+' ↓';$('downloads').append(link);
  }
  $('results').hidden=false;
  $('results').scrollIntoView({behavior:'smooth',block:'start'});
}
$('conversion').addEventListener('submit',async event => {
  event.preventDefault(); if (busy) return;
  invalidate();
  for (const [kind,ext] of [['kicad','.kicad_pcb'],['brd','.brd']]) {
    if (!files[kind] || !files[kind].name.toLowerCase().endsWith(ext)) return showError('Sélectionnez un fichier '+ext+'.');
    if (files[kind].size > 8*1024*1024) return showError('Chaque fichier est limité à 8 Mio.');
  }
  const version=revision;
  const selection={...files};
  const options={name:$('project-name').value.trim(),action:document.querySelector('input[name=action]:checked').value,via_policy:$('via-policy').value,preserve_mask:$('preserve-mask').checked};
  busyState(true); $('activity-text').textContent='Comparaison des cartes, génération et relecture du script…';
  try {
    const [kicad,brd]=await Promise.all([readFile(selection.kicad),readFile(selection.brd)]);
    const result=await responseJSON(await fetch('/api/convert',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kicad,brd,options})}));
    // Ne pas présenter un ancien résultat si les fichiers/options ont changé pendant le calcul.
    if (version===revision) render(result); else showError('Les données ont changé pendant la conversion. Relancez la vérification avec la sélection actuelle.');
  } catch(error) {showError(error.message || 'Le serveur ne répond pas.');} finally {busyState(false);}
});
fetch('/api/health').then(responseJSON).then(data => {$('revision').textContent=data.revision;}).catch(()=>showError('Le serveur local ne répond pas.'));

let rulesRevision = 0;
$('rules-form').addEventListener('input', () => {
  rulesRevision++;
  $('rules-results').hidden = true;
  $('rules-status').textContent = '';
});
$('rules-form').addEventListener('submit', async event => {
  event.preventDefault();
  const version = rulesRevision;
  const selection = {brd:$('rules-brd').files[0], kicad:$('rules-pcb').files[0], project:$('rules-pro').files[0], dru:$('rules-dru').files[0]};
  const payload = {name:$('rules-name').value.trim(), no_custom_rules:$('rules-no-dru').checked};
  $('rules-submit').disabled = true;
  $('rules-results').hidden = true;
  $('rules-status').textContent = 'Lecture des classes, comparaison des nets et préparation de la copie…';
  try {
    for (const [kind,file] of Object.entries(selection)) {
      if (!file && kind === 'dru') continue;
      if (!file || file.size > 8*1024*1024) throw new Error('Fichier manquant ou supérieur à 8 Mio.');
      payload[kind] = await readFile(file);
    }
    const result = await responseJSON(await fetch('/api/rules', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}));
    if (version !== rulesRevision) throw new Error('Les fichiers ont changé. Relancez le transfert.');
    const box = $('rules-results'); box.replaceChildren();
    const title = document.createElement('h2'); title.textContent = result.report.classes.length+' classes · '+result.report.nets+' nets · '+Object.keys(result.report.layers).length+' couches';
    const table = document.createElement('table');
    for (const values of [['Classe','Largeur mm','Clearance mm','Via / perçage mm'], ...result.report.classes.map(c => [c.class,c.after.track_width,c.after.clearance,c.after.via_diameter+' / '+c.after.via_drill])]) {
      const row = document.createElement('tr');
      for (const value of values) {const cell = document.createElement('td');cell.textContent = value;row.append(cell);}
      table.append(row);
    }
    const list = document.createElement('ul');
    for (const warning of result.report.warnings) {const item = document.createElement('li');item.textContent=warning;list.append(item);}
    const untranslated = document.createElement('p'); untranslated.textContent = Object.keys(result.report.untranslated_rules).length+' paramètres Fusion non transférés : consulter le rapport avant utilisation.';
    const links = document.createElement('div'); links.className='downloads';
    for (const [file,url] of Object.entries(result.downloads)) {
      const a = document.createElement('a');a.href=url;a.download=file;a.textContent=file+' ↓';links.append(a);
    }
    box.append(title,table,list,untranslated,links); box.hidden=false;
    $('rules-status').textContent = 'Copie préparée. Extraire le ZIP, ouvrir son projet KiCad et vérifier les valeurs dans KRT. Géométrie inchangée ; DRC non exécuté par le serveur.';
  } catch(error) {
    $('rules-status').textContent = error.message;
  } finally {
    $('rules-submit').disabled=false;
  }
});
