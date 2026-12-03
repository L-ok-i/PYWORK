(function () {
    'use strict';

    /**
     * Пикер навыков: поиск + чипы выбранного.
     * Значения уходят в форму скрытыми checkbox[name="skills"].
     */
    function initSkillsPicker() {
        var root = document.querySelector('[data-skills-picker]');
        var dataNode = document.getElementById('skills-data');
        if (!root || !dataNode) return;

        var skills = [];
        try {
            skills = JSON.parse(dataNode.textContent) || [];
        } catch (error) {
            return;
        }

        var byId = new Map(skills.map(function (skill) {
            return [String(skill.id), skill];
        }));

        var selected = new Set();
        var selectedNode = document.getElementById('skills-selected');
        if (selectedNode) {
            try {
                (JSON.parse(selectedNode.textContent) || []).forEach(function (id) {
                    selected.add(String(id));
                });
            } catch (error) {
                /* невалидный initial — стартуем с пустого набора */
            }
        }

        var listEl = root.querySelector('[data-skills-list]');
        var chipsEl = root.querySelector('[data-skills-selected]');
        var searchEl = root.querySelector('[data-skills-search]');
        var hintEl = root.querySelector('[data-skills-hint]');
        var LIMIT = 60;

        function renderChips() {
            chipsEl.innerHTML = '';

            selected.forEach(function (id) {
                var skill = byId.get(id);
                if (!skill) return;

                var chip = document.createElement('span');
                chip.className = 'skill-chip';

                var label = document.createElement('span');
                label.textContent = skill.name;

                var remove = document.createElement('button');
                remove.type = 'button';
                remove.className = 'skill-chip__remove';
                remove.textContent = '\u00d7';
                remove.setAttribute('aria-label', 'Убрать ' + skill.name);
                remove.addEventListener('click', function () {
                    selected.delete(id);
                    renderAll();
                });

                var input = document.createElement('input');
                input.type = 'checkbox';
                input.name = 'skills';
                input.value = id;
                input.checked = true;
                input.className = 'skill-chip__input';

                chip.appendChild(label);
                chip.appendChild(remove);
                chip.appendChild(input);
                chipsEl.appendChild(chip);
            });

        }

        function renderList() {
            var query = (searchEl.value || '').trim().toLowerCase();
            listEl.innerHTML = '';

            var matches = skills.filter(function (skill) {
                return !selected.has(String(skill.id))
                    && (!query || skill.name.toLowerCase().indexOf(query) !== -1);
            }).slice(0, LIMIT);

            if (!matches.length) {
                var empty = document.createElement('p');
                empty.className = 'skills-picker__empty';
                empty.textContent = query ? 'Ничего не найдено' : 'Все навыки уже выбраны';
                listEl.appendChild(empty);
                return;
            }

            matches.forEach(function (skill) {
                var option = document.createElement('button');
                option.type = 'button';
                option.className = 'skill-option';
                option.textContent = skill.name;
                option.addEventListener('click', function () {
                    selected.add(String(skill.id));
                    renderAll();
                });
                listEl.appendChild(option);
            });
        }

        function renderAll() {
            renderChips();
            renderList();
        }

        searchEl.addEventListener('input', renderList);
        renderAll();
    }

    /** «По договорённости» выключает поля зарплаты. */
    function initSalaryToggle() {
        var negotiable = document.getElementById('id_salary_negotiable');
        if (!negotiable) return;

        var salaryFields = ['id_salary_min', 'id_salary_max']
            .map(function (id) { return document.getElementById(id); })
            .filter(Boolean);

        function sync() {
            salaryFields.forEach(function (field) {
                field.disabled = negotiable.checked;
                var group = field.closest('.form-group');
                if (group) group.classList.toggle('is-disabled', negotiable.checked);
            });
        }

        negotiable.addEventListener('change', sync);
        sync();
    }

    /** Защита от двойной отправки. */
    function initSubmitGuard() {
        var form = document.querySelector('.vacancy-form');
        if (!form) return;

        form.addEventListener('submit', function () {
            var button = form.querySelector('button[type="submit"]');
            if (!button) return;

            button.disabled = true;
            button.classList.add('is-loading');
            button.textContent = 'Создаём…';
        });
    }

    document.addEventListener('DOMContentLoaded', function () {
        initSkillsPicker();
        initSalaryToggle();
        initSubmitGuard();
    });
})();
