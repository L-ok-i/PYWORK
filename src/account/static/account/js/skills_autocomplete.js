(function () {
    'use strict';
    function initSkillEditor() {
        var root = document.querySelector('[data-skill-picker]');
        var dataNode = document.getElementById('profile-skills-data');

        if (!root || !dataNode) return;

        var search = root.querySelector('[data-skill-search]');
        var suggest = root.querySelector('[data-skill-suggest]');
        var levelSelect = root.querySelector('[data-skill-level]');
        var addButton = root.querySelector('[data-skill-add]');
        var pendingList = root.querySelector('[data-skill-pending]');
        var store = root.querySelector('[data-skill-store]');
        var hint = document.querySelector('[data-skill-hint]');

        if (!search || !suggest || !levelSelect || !addButton || !pendingList || !store) {
            return;
        }

        var skills = [];
        try {
            skills = JSON.parse(dataNode.textContent) || [];
        } catch (error) {
            return;
        }

        var LIMIT = 8;
        var defaultHint = hint ? hint.textContent.trim() : '';
        var pending = loadPending();

        var levelLabels = {};
        Array.prototype.forEach.call(levelSelect.options, function (option) {
            levelLabels[option.value] = option.textContent.trim();
        });

        var normalize = function (value) {
            return (value || '')
                .trim()
                .toLowerCase()
                .replace(/ё/g, 'е');
        };

        var byName = new Map();
        skills.forEach(function (skill) {
            byName.set(normalize(skill.name), skill);
        });

        var matches = [];
        var activeIndex = -1;

        function loadPending() {
            var node = document.getElementById('pending-skills-data');
            if (!node) return [];

            try {
                var parsed = JSON.parse(node.textContent);
                return Array.isArray(parsed) ? parsed : [];
            } catch (error) {
                return [];
            }
        }

        function syncStore() {
            store.value = JSON.stringify(pending.map(function (item) {
                return { id: item.id, level: item.level };
            }));
        }

        function updateHint() {
            if (!hint) return;

            hint.classList.remove('is-error');
            if (pending.length) {
                hint.textContent = 'Новых навыков: ' + pending.length
                    + ' — сохранятся после нажатия «Сохранить изменения».';
            } else {
                hint.textContent = defaultHint;
            }
        }

        function close() {
            suggest.hidden = true;
            suggest.innerHTML = '';
            search.setAttribute('aria-expanded', 'false');
            matches = [];
            activeIndex = -1;
        }

        function setError(message) {
            if (!hint) return;
            hint.textContent = message;
            hint.classList.add('is-error');
        }

        function renderPending() {
            pendingList.innerHTML = '';

            pending.forEach(function (item, index) {
                var row = document.createElement('li');
                row.className = 'skill-pending__item';

                var label = document.createElement('span');
                label.textContent = item.name + ' — ' + (item.levelLabel || '');

                var remove = document.createElement('button');
                remove.type = 'button';
                remove.className = 'skill-pending__remove';
                remove.textContent = '×';
                remove.setAttribute('aria-label', 'Убрать ' + item.name);
                remove.addEventListener('click', function () {
                    pending.splice(index, 1);
                    syncStore();
                    renderPending();
                    updateHint();
                });

                row.appendChild(label);
                row.appendChild(remove);
                pendingList.appendChild(row);
            });

            pendingList.hidden = !pending.length;
        }

        function findMatches(query) {
            var q = normalize(query);
            if (!q) return skills.slice(0, LIMIT);

            var starts = [];
            var contains = [];

            skills.forEach(function (skill) {
                var name = normalize(skill.name);
                if (name.indexOf(q) === 0) {
                    starts.push(skill);
                } else if (name.indexOf(q) !== -1) {
                    contains.push(skill);
                }
            });

            return starts.concat(contains).slice(0, LIMIT);
        }

        function setActive(index) {
            var items = suggest.querySelectorAll('.skill-suggest__item');
            if (!items.length) return;

            if (index < 0) index = items.length - 1;
            if (index >= items.length) index = 0;

            activeIndex = index;
            Array.prototype.forEach.call(items, function (item, i) {
                item.classList.toggle('is-active', i === index);
                item.setAttribute('aria-selected', i === index ? 'true' : 'false');
            });
            items[index].scrollIntoView({ block: 'nearest' });
        }

        function render(list) {
            suggest.innerHTML = '';
            matches = list;
            activeIndex = -1;

            if (!list.length) {
                var empty = document.createElement('div');
                empty.className = 'skill-suggest__empty';
                empty.textContent = 'Ничего не найдено';
                suggest.appendChild(empty);
                suggest.hidden = false;
                search.setAttribute('aria-expanded', 'true');
                return;
            }

            list.forEach(function (skill, index) {
                var option = document.createElement('button');
                option.type = 'button';
                option.className = 'skill-suggest__item';
                option.setAttribute('role', 'option');
                option.setAttribute('aria-selected', 'false');
                option.textContent = skill.name;

                option.addEventListener('mouseenter', function () {
                    setActive(index);
                });
                option.addEventListener('mousedown', function (event) {
                    // Не даём полю потерять фокус до клика.
                    event.preventDefault();
                });
                option.addEventListener('click', function () {
                    search.value = skill.name;
                    clearError();
                    close();
                    search.focus();
                });

                suggest.appendChild(option);
            });

            suggest.hidden = false;
            search.setAttribute('aria-expanded', 'true');
        }

        function clearError() {
            if (!hint) return;
            hint.classList.remove('is-error');
            updateHint();
        }

        function resolveExact() {
            var exact = byName.get(normalize(search.value));
            if (!exact) return null;

            search.value = exact.name;
            return exact;
        }

        function addPending(skill) {
            var exists = pending.some(function (item) {
                return String(item.id) === String(skill.id);
            });

            if (exists) {
                setError('Этот навык уже добавлен в список.');
                return;
            }

            var level = levelSelect.value;

            pending.push({
                id: skill.id,
                name: skill.name,
                level: level,
                levelLabel: levelLabels[level] || '',
            });

            syncStore();
            renderPending();
            updateHint();
            search.value = '';
            close();
            search.focus();
        }

        function commitFromInput() {
            var skill = resolveExact();
            if (!skill) {
                setError('Выберите навык из списка подсказок.');
                search.focus();
                render(findMatches(search.value));
                return;
            }
            addPending(skill);
        }

        search.addEventListener('input', function () {
            clearError();
            render(findMatches(search.value));
        });

        search.addEventListener('focus', function () {
            if (search.value.trim()) render(findMatches(search.value));
        });

        search.addEventListener('blur', function () {
            resolveExact();
            window.setTimeout(close, 120);
        });

        search.addEventListener('keydown', function (event) {
            var isOpen = !suggest.hidden && matches.length > 0;

            switch (event.key) {
                case 'ArrowDown':
                    event.preventDefault();
                    if (!isOpen) {
                        render(findMatches(search.value));
                    } else {
                        setActive(activeIndex + 1);
                    }
                    break;

                case 'ArrowUp':
                    event.preventDefault();
                    if (!isOpen) {
                        render(findMatches(search.value));
                    } else {
                        setActive(activeIndex - 1);
                    }
                    break;

                case 'Enter':
                    // Enter не должен отправлять всю форму профиля.
                    event.preventDefault();
                    if (isOpen) {
                        var picked = matches[activeIndex >= 0 ? activeIndex : 0];
                        if (picked) {
                            search.value = picked.name;
                            addPending(picked);
                        }
                    } else {
                        commitFromInput();
                    }
                    break;

                case 'Escape':
                    close();
                    break;

                case 'Tab':
                    resolveExact();
                    close();
                    break;
            }
        });

        addButton.addEventListener('click', function () {
            if (search.value.trim()) {
                commitFromInput();
            } else {
                setError('Начните вводить название навыка.');
                search.focus();
            }
        });

        document.addEventListener('click', function (event) {
            if (!root.contains(event.target)) close();
        });

        renderPending();
        syncStore();
    }

    document.addEventListener('DOMContentLoaded', initSkillEditor);
})();
