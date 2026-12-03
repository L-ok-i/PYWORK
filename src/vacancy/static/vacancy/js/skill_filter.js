(function () {
    'use strict';

    function initSkillFilter() {
        var root = document.querySelector('[data-skill-filter]');
        var dataNode = document.getElementById('skill-filter-data');

        if (!root || !dataNode) return;

        var skills = [];
        try {
            skills = JSON.parse(dataNode.textContent) || [];
        } catch (error) {
            return;
        }

        var search = root.querySelector('[data-skill-filter-search]');
        var suggest = root.querySelector('[data-skill-filter-suggest]');
        var chipsEl = root.querySelector('[data-skill-filter-selected]');
        var hint = root.querySelector('[data-skill-filter-hint]');
        var form = root.closest('form');

        if (!search || !suggest || !chipsEl) return;

        var LIMIT = 8;
        var defaultHint = hint ? hint.textContent.trim() : '';

        var byName = new Map();
        skills.forEach(function (skill) {
            byName.set(normalize(skill.name), skill);
        });

        var popular = new Map();
        document.querySelectorAll('[data-popular-skill]').forEach(function (input) {
            popular.set(String(input.value), input);
            input.addEventListener('change', updateHint);
        });

        var selected = new Set();
        chipsEl.querySelectorAll('.skill-chip[data-skill-id]').forEach(function (chip) {
            selected.add(String(chip.dataset.skillId));
        });

        var matches = [];
        var activeIndex = -1;
        var nameInput = null;

        function normalize(value) {
            return (value || '')
                .trim()
                .toLowerCase()
                .replace(/ё/g, 'е');
        }

        function chosen(id) {
            var input = popular.get(String(id));
            return selected.has(String(id)) || Boolean(input && input.checked);
        }

        function updateHint() {
            if (!hint) return;

            var count = selected.size;
            popular.forEach(function (input) {
                if (input.checked) count += 1;
            });

        }

        function close() {
            suggest.hidden = true;
            suggest.innerHTML = '';
            search.setAttribute('aria-expanded', 'false');
            matches = [];
            activeIndex = -1;
        }

        function findMatches(query) {
            var q = normalize(query);

            if (!q) {
                return skills.filter(function (skill) {
                    return !chosen(skill.id);
                }).slice(0, LIMIT);
            }

            var starts = [];
            var contains = [];

            skills.forEach(function (skill) {
                if (chosen(skill.id)) return;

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
            var items = suggest.querySelectorAll('.skill-filter__option');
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
                empty.className = 'skill-filter__empty';
                empty.textContent = 'Ничего не найдено';
                suggest.appendChild(empty);
                suggest.hidden = false;
                search.setAttribute('aria-expanded', 'true');
                return;
            }

            list.forEach(function (skill, index) {
                var option = document.createElement('button');
                option.type = 'button';
                option.className = 'skill-filter__option';
                option.setAttribute('role', 'option');
                option.setAttribute('aria-selected', 'false');
                option.textContent = skill.name;

                option.addEventListener('mouseenter', function () {
                    setActive(index);
                });
                option.addEventListener('mousedown', function (event) {
                    event.preventDefault();
                });
                option.addEventListener('click', function () {
                    addSkill(skill);
                });

                suggest.appendChild(option);
            });

            suggest.hidden = false;
            search.setAttribute('aria-expanded', 'true');
        }

        function addChip(skill) {
            var id = String(skill.id);

            var chip = document.createElement('span');
            chip.className = 'skill-chip';
            chip.dataset.skillId = id;

            var label = document.createElement('span');
            label.className = 'skill-chip__label';
            label.textContent = skill.name;

            var remove = document.createElement('button');
            remove.type = 'button';
            remove.className = 'skill-chip__remove';
            remove.textContent = '\u00d7';
            remove.setAttribute('aria-label', 'Убрать ' + skill.name);

            var input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'skill';
            input.value = id;

            chip.appendChild(label);
            chip.appendChild(remove);
            chip.appendChild(input);
            chipsEl.appendChild(chip);
            selected.add(id);
        }

        function addSkill(skill) {
            var id = String(skill.id);
            var popularInput = popular.get(id);

            if (popularInput) {
                popularInput.checked = true;
            } else if (!selected.has(id)) {
                addChip(skill);
            }

            updateHint();
            search.value = '';
            close();
            search.focus();
        }

        function commitExact() {
            var exact = byName.get(normalize(search.value));
            if (!exact) return false;

            addSkill(exact);
            return true;
        }

        function setSkillName(value) {
            if (!value) {
                if (nameInput) {
                    nameInput.remove();
                    nameInput = null;
                }
                return;
            }

            if (!nameInput) {
                nameInput = document.createElement('input');
                nameInput.type = 'hidden';
                nameInput.name = 'skill_name';
                nameInput.setAttribute('data-skill-name-input', '');
                root.appendChild(nameInput);
            }
            nameInput.value = value;
        }

        chipsEl.addEventListener('click', function (event) {
            var button = event.target.closest('.skill-chip__remove');
            if (!button) return;

            var chip = button.closest('.skill-chip');
            if (!chip) return;

            selected.delete(String(chip.dataset.skillId));
            chip.remove();
            updateHint();
        });

        search.addEventListener('input', function () {
            render(findMatches(search.value));
        });

        search.addEventListener('focus', function () {
            if (search.value.trim()) render(findMatches(search.value));
        });

        search.addEventListener('blur', function () {
            var exact = byName.get(normalize(search.value));
            if (exact) search.value = exact.name;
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
                    event.preventDefault();
                    if (isOpen) {
                        var picked = matches[activeIndex >= 0 ? activeIndex : 0];
                        if (picked) addSkill(picked);
                    } else {
                        commitExact();
                    }
                    break;

                case 'Escape':
                    close();
                    break;

                case 'Tab':
                    close();
                    break;
            }
        });

        if (form) {
            form.addEventListener('submit', function () {
                var value = search.value.trim();
                if (!value) {
                    setSkillName('');
                    return;
                }

                var exact = byName.get(normalize(value));
                if (exact) {
                    addSkill(exact);
                    setSkillName('');
                } else {
                    setSkillName(value);
                }
            });
        }

        document.addEventListener('click', function (event) {
            if (!root.contains(event.target)) close();
        });

        updateHint();
    }

    document.addEventListener('DOMContentLoaded', initSkillFilter);
})();
