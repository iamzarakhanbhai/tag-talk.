/* Styled, keyboard-operable catalog selects; native controls remain the data source. */
(() => {
  const controls = [];
  const closeAll = except => controls.forEach(control => { if (control !== except) control.close(); });

  document.querySelectorAll('.filters select').forEach(select => {
    const label = select.getAttribute('aria-label') || select.closest('label')?.firstChild?.textContent.trim() || 'Фильтр';
    const wrapper = document.createElement('div');
    wrapper.className = 'catalog-select';
    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'catalog-select-trigger';
    trigger.setAttribute('role', 'combobox');
    trigger.setAttribute('aria-haspopup', 'listbox');
    trigger.setAttribute('aria-expanded', 'false');
    trigger.setAttribute('aria-controls', select.id + '-options');
    const list = document.createElement('ul');
    list.id = select.id + '-options';
    list.className = 'catalog-options';
    list.setAttribute('role', 'listbox');
    list.setAttribute('aria-label', label);
    list.hidden = true;
    const options = [...select.options].map((option, index) => {
      const item = document.createElement('li');
      item.id = select.id + '-option-' + index;
      item.setAttribute('role', 'option');
      item.textContent = option.textContent;
      item.dataset.index = index;
      if (option.disabled) item.setAttribute('aria-disabled', 'true');
      list.append(item);
      return item;
    });
    wrapper.append(trigger, list);
    select.after(wrapper);
    select.hidden = true;
    // CSS fallback remains usable if this script fails to load.
    let active = select.selectedIndex;
    let typed = '', typedAt = 0;
    const control = {
      close() {
        list.hidden = true;
        trigger.setAttribute('aria-expanded', 'false');
        trigger.removeAttribute('aria-activedescendant');
        wrapper.classList.remove('is-open');
      },
      sync() {
        trigger.textContent = select.selectedOptions[0]?.textContent || label;
        trigger.setAttribute('aria-label', label + ': ' + trigger.textContent);
        trigger.disabled = select.disabled;
        wrapper.classList.toggle('has-selection', select.value !== select.options[0]?.value);
        options.forEach((item, index) => item.setAttribute('aria-selected', String(index === select.selectedIndex)));
        active = select.selectedIndex;
      }
    };
    const highlight = index => {
      active = index;
      options.forEach((item, i) => item.classList.toggle('is-active', i === index));
      trigger.setAttribute('aria-activedescendant', options[index].id);
      const top=options[index].offsetTop, bottom=top+options[index].offsetHeight;
      if(top<list.scrollTop)list.scrollTop=top;
      else if(bottom>list.scrollTop+list.clientHeight)list.scrollTop=bottom-list.clientHeight;
    };
    const open = () => {
      closeAll(control);
      list.hidden = false;
      wrapper.classList.add('is-open');
      const rect=trigger.getBoundingClientRect();
      wrapper.classList.toggle('opens-up',innerHeight-rect.bottom<240&&rect.top>innerHeight-rect.bottom);
      trigger.setAttribute('aria-expanded', 'true');
      highlight(Math.max(0, select.selectedIndex));
    };
    const choose = index => {
      if (select.options[index]?.disabled) return;
      select.selectedIndex = index;
      control.sync();
      control.close();
      select.dispatchEvent(new Event('change', {bubbles:true}));
      trigger.focus({preventScroll:true});
    };
    trigger.addEventListener('click', () => list.hidden ? open() : control.close());
    // Keep focus on the combobox until an option is selected.
    list.addEventListener('pointerdown', event => event.preventDefault());
    list.addEventListener('click', event => {
      event.preventDefault();
      const item = event.target.closest('[role=option]');
      if (item) choose(Number(item.dataset.index));
    });
    trigger.addEventListener('keydown', event => {
      const {key} = event;
      if (key === 'Tab') { control.close(); return; }
      if (key === 'Escape') { event.preventDefault(); control.close(); return; }
      if (key === 'Enter' || key === ' ') {
        event.preventDefault();
        list.hidden ? open() : choose(active);
        return;
      }
      if (['ArrowDown','ArrowUp','Home','End'].includes(key)) {
        event.preventDefault();
        if (list.hidden) { open(); if (key.startsWith('Arrow')) return; }
        let next = key === 'Home' ? 0 : key === 'End' ? options.length-1 : (active + (key === 'ArrowDown' ? 1 : -1) + options.length) % options.length;
        const direction = key === 'ArrowUp' || key === 'End' ? -1 : 1;
        for (let i=0; i<options.length && select.options[next].disabled; i++) next=(next+direction+options.length)%options.length;
        highlight(next);
        return;
      }
      if (key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
        event.preventDefault();
        const now = Date.now();
        typed = (now-typedAt > 700 ? '' : typed) + key.toLocaleLowerCase();
        typedAt = now;
        const index = [...select.options].findIndex(option => !option.disabled && option.textContent.trim().toLocaleLowerCase().startsWith(typed));
        if (index >= 0) { if (list.hidden) open(); highlight(index); }
      }
    });
    wrapper.addEventListener('focusout', event => { if (!wrapper.contains(event.relatedTarget)) control.close(); });
    select.addEventListener('change', () => { control.sync(); if (!list.hidden) highlight(select.selectedIndex); });
    controls.push(control);
    control.sync();
  });
  document.addEventListener('pointerdown', event => { if (!event.target.closest('.catalog-select')) closeAll(); });
  document.querySelectorAll('#resetCases,#resetPeople').forEach(button => button.addEventListener('click', () => {
    closeAll(); controls.forEach(control => control.sync());
  }));
})();
