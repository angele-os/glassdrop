import { useState } from 'react';
import { save } from './api.js';
import './settings.css';

export function Settings() {
  const [name, setName] = useState('');
  return (
    <form className="settings" onSubmit={(e) => { e.preventDefault(); save({ name }); }}>
      <label className="settings__field">Workshop name
        <input value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <button className="settings__save">Save</button>
    </form>
  );
}
