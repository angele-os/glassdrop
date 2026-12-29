// resolves when the server has stored the settings, rejects when it refuses them
export async function save(settings) {
  const answer = await fetch('/api/settings', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(settings) });
  if (!answer.ok) throw new Error(`Settings refused: ${answer.status}`);
}
