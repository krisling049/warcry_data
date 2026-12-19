'use strict';

const WEAPON_COLUMNS = [
  {key: 'runemark', label: 'Runemark', kind: 'text', size: 12},
  {key: 'attacks', label: 'Attacks', kind: 'int'},
  {key: 'strength', label: 'Strength', kind: 'int'},
  {key: 'dmg_hit', label: 'Dmg hit', kind: 'int'},
  {key: 'dmg_crit', label: 'Dmg crit', kind: 'int'},
  {key: 'min_range', label: 'Min range', kind: 'int'},
  {key: 'max_range', label: 'Max range', kind: 'int'},
];
const FACTION_COLUMNS = [
  {key: 'name', label: 'Name', kind: 'text', size: 32},
  {key: 'grand_alliance', label: 'Grand alliance', kind: 'text', size: 12},
  {key: 'bladeborn', label: 'Bladeborn', kind: 'bool'},
  {key: 'heroes_all', label: 'Heroes all', kind: 'bool'},
];
const SUBFACTION_COLUMNS = [
  {key: 'name', label: 'Name', kind: 'text', size: 32},
  {key: 'faction', label: 'Faction', kind: 'text', size: 32},
  {key: 'bladeborn', label: 'Bladeborn', kind: 'bool'},
  {key: 'heroes_all', label: 'Heroes all', kind: 'bool'},
];
const STATS = ['movement', 'toughness', 'wounds', 'points'];
const FILE_SUFFIXES = {fighters: '_fighters.json', abilities: '_abilities.json'};
const RUNEMARKS = 'runemarks';

const $ = (id) => document.getElementById(id);
const treeEl = $('tree');
const editorEl = $('editor');
const statusEl = $('status');
const filterEl = $('filter');

let meta = {grand_alliances: [], ability_costs: [], data: '', runemarks_file: ''};
let folders = new Map();
let contextFolder = '';
let current = null;
let uid = 0;

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === 'class') node.className = value;
    else if (key in node) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children);
  return node;
}

function labelOf(key) {
  const text = key.replaceAll('_', ' ');
  return text[0].toUpperCase() + text.slice(1);
}

async function api(method, path, params = {}, body = {}) {
  const options = {method};
  if (method !== 'GET') {
    options.headers = {'Content-Type': 'application/json'};
    options.body = JSON.stringify(body);
  }
  const response = await fetch(`${path}?${new URLSearchParams(params)}`, options);
  const payload = await response.json();
  if (!response.ok) throw new Error((payload.errors ?? [response.statusText]).join('\n'));
  return payload;
}

async function run(action, title = 'Error') {
  try {
    await action();
  } catch (error) {
    showMessage(title, error.message);
  }
}

function showMessage(title, text) {
  const dialog = $('message-dialog');
  if (dialog.open) {
    $('message-text').textContent += `\n\n${title}\n${text}`;
    return;
  }
  $('message-title').textContent = title;
  $('message-text').textContent = text;
  dialog.showModal();
}

function readInt(input, label) {
  const value = input.value.trim();
  if (!/^-?\d+$/.test(value)) throw new Error(`${label} must be a whole number`);
  return Number(value);
}

function readRunemarks(input) {
  return input.value.split(',').map((r) => r.trim()).filter(Boolean);
}

function fileLabel(folder, type) {
  if (type === RUNEMARKS) return `${meta.data}/${meta.runemarks_file}`;
  return `${meta.data}/${folder}/${folder.split('/').pop()}${FILE_SUFFIXES[type]}`;
}

// ---- Tree

async function loadTree() {
  const tree = await api('GET', '/api/tree');
  folders = new Map(tree.folders.map((f) => [f.id, f]));
  renderTree();
  if (tree.problems.length) showMessage('Cannot read all data', tree.problems.join('\n'));
}

function details(key, text, open, cls) {
  const node = el('details', {class: cls}, el('summary', {}, text));
  node.dataset.key = key;
  node.open = open.has(key);
  return node;
}

function nodeButton(folder, type, id, name, detail, search) {
  const button = el('button', {class: 'node', type: 'button', title: name}, name,
    el('span', {class: 'detail'}, detail ? ` (${detail})` : ''));
  Object.assign(button.dataset, {folder, type, id, search: `${name}\n${search}`.toLowerCase()});
  button.addEventListener('click', () => run(() => select(folder, type, id)));
  return button;
}

function renderTree() {
  const open = new Set([...treeEl.querySelectorAll('details[open]')].map((d) => d.dataset.key));
  const groups = new Map();
  treeEl.replaceChildren(nodeButton('', RUNEMARKS, '', 'Runemark list', meta.runemarks_file, 'runemarks'));
  for (const f of folders.values()) {
    let parent = treeEl;
    if (f.group) {
      if (!groups.has(f.group)) {
        groups.set(f.group, details(`g:${f.group}`, f.group, open, 'group'));
        treeEl.append(groups.get(f.group));
      }
      parent = groups.get(f.group);
    }
    const folderEl = details(`f:${f.id}`, f.name, open, 'folder');
    folderEl.dataset.id = f.id;
    folderEl.dataset.search = `${f.group}\n${f.name}`.toLowerCase();
    folderEl.querySelector('summary').addEventListener('click', () => setContext(f.id));
    for (const [type, items] of Object.entries(f.lists)) {
      const listEl = details(`l:${f.id}:${type}`, `${labelOf(type)} (${items.length})`, open, 'list');
      for (const item of items) {
        listEl.append(nodeButton(f.id, type, item._id, item.name, item.detail, item.runemarks));
      }
      folderEl.append(listEl);
    }
    parent.append(folderEl);
  }
  markSelection();
  applyFilter();
}

function setContext(folder) {
  contextFolder = folder;
  markSelection();
}

function markSelection() {
  for (const summary of treeEl.querySelectorAll('summary')) {
    summary.classList.toggle('context', summary.parentElement.dataset.id === contextFolder);
  }
  let selected = null;
  for (const node of treeEl.querySelectorAll('.node')) {
    const match = current !== null && !current.isNew && node.dataset.folder === current.folder
      && node.dataset.type === current.type && node.dataset.id === currentId();
    node.classList.toggle('selected', match);
    if (match) selected = node;
  }
  if (selected) {
    for (let d = selected.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
    selected.scrollIntoView({block: 'nearest'});
  }
}

function applyFilter() {
  const text = filterEl.value.trim().toLowerCase();
  for (const folderEl of treeEl.querySelectorAll('details.folder')) {
    const folderHit = !text || folderEl.dataset.search.includes(text);
    let hits = 0;
    for (const node of folderEl.querySelectorAll('.node')) {
      const visible = folderHit || node.dataset.search.includes(text);
      node.hidden = !visible;
      if (visible) hits++;
    }
    if (text && !folderHit) {
      for (const listEl of folderEl.querySelectorAll('details.list')) {
        listEl.open = listEl.querySelector('.node:not([hidden])') !== null;
      }
      folderEl.open = hits > 0;
    }
    folderEl.hidden = !folderHit && hits === 0;
  }
  for (const groupEl of treeEl.querySelectorAll('details.group')) {
    groupEl.hidden = !groupEl.querySelector('details.folder:not([hidden])');
    if (text && !groupEl.hidden) groupEl.open = true;
  }
}

// ---- Forms

function formBuilder() {
  const element = el('div', {class: 'form'});
  const inputs = {};
  const add = (label, control, focusable = control) => {
    focusable.id = `field-${++uid}`;
    element.append(el('label', {htmlFor: focusable.id}, label), control);
    return focusable;
  };
  return {
    element,
    inputs,
    info(label, value) {
      element.append(el('span', {class: 'info-label'}, label), el('span', {class: 'info'}, String(value ?? '')));
    },
    text(label, key, value) {
      inputs[key] = add(label, el('input', {class: 'wide', type: 'text', value: value ?? ''}));
    },
    int(label, key, value) {
      inputs[key] = add(label, el('input', {class: 'number', type: 'number', step: 1, value: value ?? ''}));
    },
    choice(label, key, value, options) {
      const choices = options.includes(value ?? '') ? options : [value, ...options];
      const select = el('select', {class: 'wide'}, ...choices.map((o) => el('option', {value: o}, o || '(none)')));
      select.value = value ?? '';
      inputs[key] = add(label, select);
    },
    textarea(label, key, value) {
      inputs[key] = add(label, el('textarea', {value: value ?? ''}));
    },
    checkbox(label, key, value) {
      inputs[key] = add(label, el('input', {type: 'checkbox', checked: Boolean(value)}));
    },
    rows(label, columns, items, defaults) {
      const table = rowTable(columns, items, defaults);
      element.append(el('span', {class: 'info-label'}, label), table.element);
      return table;
    },
  };
}

function rowTable(columns, items, defaults) {
  const body = el('tbody');
  const head = el('thead', {}, el('tr', {}, ...columns.map((c) => el('th', {}, c.label)), el('th')));
  const addRow = (values) => {
    const cells = columns.map((c) => {
      const input = c.kind === 'bool'
        ? el('input', {type: 'checkbox', checked: Boolean(values[c.key])})
        : c.kind === 'int'
          ? el('input', {class: 'number', type: 'number', step: 1, value: values[c.key] ?? ''})
          : el('input', {type: 'text', size: c.size, value: values[c.key] ?? ''});
      input.dataset.key = c.key;
      input.setAttribute('aria-label', c.label);
      return el('td', {}, input);
    });
    const remove = el('button', {type: 'button'}, 'Remove');
    const row = el('tr', {}, ...cells, el('td', {}, remove));
    remove.addEventListener('click', () => row.remove());
    body.append(row);
  };
  items.forEach(addRow);
  const add = el('button', {type: 'button'}, 'Add');
  add.addEventListener('click', () => addRow(defaults));
  return {
    element: el('div', {}, el('table', {class: 'rows'}, head, body), add),
    read() {
      return [...body.rows].map((row, i) => Object.fromEntries(columns.map((c) => {
        const input = row.querySelector(`[data-key="${c.key}"]`);
        if (c.kind === 'bool') return [c.key, input.checked];
        if (c.kind === 'int') return [c.key, readInt(input, `${c.label} in row ${i + 1}`)];
        return [c.key, input.value.trim()];
      })));
    },
  };
}

function fighterForm(fighter) {
  const b = formBuilder();
  b.info('ID', fighter._id);
  b.text('Name', 'name', fighter.name);
  b.checkbox('Singleton', 'singleton', fighter.singleton);
  for (const stat of STATS) b.int(labelOf(stat), stat, fighter[stat]);
  b.text('Runemarks (comma separated, with faction and subfaction)', 'runemarks', (fighter.runemarks ?? []).join(', '));
  const weapons = b.rows('Weapons', WEAPON_COLUMNS, fighter.weapons ?? [], {min_range: 0});
  return {
    element: b.element,
    read: () => ({
      name: b.inputs.name.value,
      singleton: b.inputs.singleton.checked,
      ...Object.fromEntries(STATS.map((s) => [s, readInt(b.inputs[s], labelOf(s))])),
      weapons: weapons.read(),
      runemarks: readRunemarks(b.inputs.runemarks),
    }),
  };
}

function abilityForm(ability) {
  const b = formBuilder();
  b.info('ID', ability._id);
  b.text('Name', 'name', ability.name);
  b.choice('Cost', 'cost', ability.cost, meta.ability_costs);
  b.text('Runemarks (comma separated, with faction or subfaction)', 'runemarks', (ability.runemarks ?? []).join(', '));
  b.textarea('Description', 'description', ability.description);
  return {
    element: b.element,
    read: () => ({
      name: b.inputs.name.value,
      cost: b.inputs.cost.value,
      description: b.inputs.description.value,
      runemarks: readRunemarks(b.inputs.runemarks),
    }),
  };
}

function runemarkListForm(list) {
  const b = formBuilder();
  const factions = b.rows('Faction runemarks', FACTION_COLUMNS, list.factions ?? [],
    {grand_alliance: meta.grand_alliances[0]});
  const subfactionRows = (list.factions ?? []).flatMap((f) => (f.subfactions ?? []).map((s) => ({...s, faction: f.name})));
  const subfactions = b.rows('Subfaction runemarks', SUBFACTION_COLUMNS, subfactionRows, {});
  b.textarea('Other runemarks (comma separated)', 'other', (list.other ?? []).join(', '));
  return {
    element: b.element,
    read: () => {
      const read = factions.read().map((f) => ({...f, subfactions: []}));
      const byName = new Map(read.map((f) => [f.name, f]));
      subfactions.read().forEach(({faction, ...subfaction}, i) => {
        if (!byName.has(faction)) throw new Error(`Subfaction runemarks row ${i + 1}: no faction runemark ${faction}`);
        byName.get(faction).subfactions.push(subfaction);
      });
      return {factions: read, other: readRunemarks(b.inputs.other)};
    },
  };
}

// ---- Editor

function currentId() {
  return current.type === RUNEMARKS ? '' : current.entity._id;
}

function snapshot() {
  const controls = editorEl.querySelectorAll('input, select, textarea');
  return JSON.stringify([...controls].map((c) => (c.type === 'checkbox' ? c.checked : c.value)));
}

function isDirty() {
  return current !== null && (current.isNew || snapshot() !== current.baseline);
}

function confirmDiscard() {
  return !isDirty() || window.confirm('Discard the unsaved changes?');
}

function show(folder, type, entity, isNew) {
  const form = type === 'fighters' ? fighterForm(entity)
    : type === 'abilities' ? abilityForm(entity)
      : runemarkListForm(entity);
  editorEl.replaceChildren(...(isNew ? [el('span', {class: 'badge'}, 'New - not saved')] : []), form.element);
  current = {folder, type, entity, isNew, read: form.read, baseline: snapshot()};
  const hash = type === RUNEMARKS ? `#${RUNEMARKS}` : `#${folder}/${type}/${currentId()}`;
  history.replaceState(null, '', isNew ? location.pathname : hash);
  statusEl.textContent = `${isNew ? 'NEW - ' : ''}${fileLabel(folder, type)}`;
  if (folder) setContext(folder);
  else markSelection();
}

function clearEditor() {
  current = null;
  editorEl.replaceChildren(el('p', {class: 'hint'}, 'Select the runemark list, a fighter or an ability.'));
  history.replaceState(null, '', location.pathname);
  markSelection();
}

async function select(folder, type, id) {
  if (current && current.folder === folder && current.type === type && currentId() === id) return;
  if (!confirmDiscard()) return;
  show(folder, type, await api('GET', '/api/entity', {folder, type, id}), false);
}

// ---- Actions

async function save() {
  if (!current) return;
  let edited;
  try {
    edited = current.read();
  } catch (error) {
    showMessage('Cannot save', error.message);
    return;
  }
  const {folder, type} = current;
  const saved = await api('PUT', '/api/entity', {folder, type, id: currentId()}, edited);
  show(folder, type, saved, false);
  await loadTree();
  statusEl.textContent = `Saved ${fileLabel(folder, type)}`;
}

async function newEntity(type) {
  if (!contextFolder) {
    showMessage(`New ${type}`, 'Select a folder first.');
    return;
  }
  if (!confirmDiscard()) return;
  show(contextFolder, type, await api('POST', '/api/new', {folder: contextFolder, type}), true);
}

async function duplicate() {
  if (!current || current.type === RUNEMARKS || current.isNew) {
    showMessage('Duplicate', 'Select a saved fighter or ability.');
    return;
  }
  if (!confirmDiscard()) return;
  const {folder, type} = current;
  show(folder, type, await api('POST', '/api/duplicate', {folder, type, id: currentId()}), false);
  await loadTree();
}

async function deleteEntity() {
  if (!current || current.type === RUNEMARKS) {
    showMessage('Delete', 'Select a fighter or ability.');
    return;
  }
  if (!window.confirm(`Delete ${current.entity.name || 'this new item'}?`)) return;
  if (!current.isNew) await api('DELETE', '/api/entity', {folder: current.folder, type: current.type, id: currentId()});
  clearEditor();
  await loadTree();
}

function newWarband() {
  if (!confirmDiscard()) return;
  const dialog = $('warband-dialog');
  const fields = dialog.querySelector('form').elements;
  fields.grand_alliance.replaceChildren(...meta.grand_alliances.map((a) => el('option', {value: a}, a)));
  const group = folders.get(contextFolder)?.group;
  if (meta.grand_alliances.includes(group)) fields.grand_alliance.value = group;
  fields.warband_name.value = '';
  dialog.showModal();
}

async function createWarband() {
  const fields = $('warband-dialog').querySelector('form').elements;
  const created = await api('POST', '/api/warband', {},
    {grand_alliance: fields.grand_alliance.value, name: fields.warband_name.value});
  current = null;
  await loadTree();
  await select('', RUNEMARKS, '');
  setContext(created.id);
}

async function deleteFolder() {
  const folder = folders.get(contextFolder);
  if (!folder) {
    showMessage('Delete folder', 'Select a folder first.');
    return;
  }
  if (!window.confirm(`Delete the fighters and abilities files in ${folder.id}? The runemark list does not change.`)) return;
  await api('DELETE', '/api/folder', {folder: folder.id});
  if (current && current.folder === folder.id) clearEditor();
  contextFolder = '';
  await loadTree();
}

async function validateAll() {
  const {errors} = await api('GET', '/api/validate');
  if (errors.length) showMessage(`${errors.length} validation errors`, errors.join('\n'));
  else showMessage('Validate all', 'Validation passed.');
}

async function reload() {
  if (!confirmDiscard()) return;
  const previous = current && !current.isNew ? {...current, id: currentId()} : null;
  clearEditor();
  await loadTree();
  if (previous) await select(previous.folder, previous.type, previous.id).catch(() => clearEditor());
}

// ---- Start

$('save').addEventListener('click', () => run(save, 'Cannot save'));
$('new-fighter').addEventListener('click', () => run(() => newEntity('fighters')));
$('new-ability').addEventListener('click', () => run(() => newEntity('abilities')));
$('duplicate').addEventListener('click', () => run(duplicate));
$('delete').addEventListener('click', () => run(deleteEntity));
$('new-warband').addEventListener('click', newWarband);
$('delete-folder').addEventListener('click', () => run(deleteFolder));
$('validate').addEventListener('click', () => run(validateAll));
$('reload').addEventListener('click', () => run(reload));
filterEl.addEventListener('input', applyFilter);
$('warband-dialog').addEventListener('close', (event) => {
  if (event.target.returnValue === 'create') run(createWarband, 'Cannot create warband');
});
document.addEventListener('keydown', (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === 's') {
    event.preventDefault();
    run(save, 'Cannot save');
  }
});
window.addEventListener('beforeunload', (event) => {
  if (isDirty()) event.preventDefault();
});

run(async () => {
  const hash = location.hash.slice(1);
  const parts = hash.split('/');
  meta = await api('GET', '/api/meta');
  document.title = `Warcry data editor - ${meta.data}`;
  clearEditor();
  await loadTree();
  if (hash === RUNEMARKS) {
    await select('', RUNEMARKS, '');
  } else if (parts.length >= 3) {
    const id = parts.pop();
    const type = parts.pop();
    if (folders.has(parts.join('/'))) await select(parts.join('/'), type, id);
  }
});
