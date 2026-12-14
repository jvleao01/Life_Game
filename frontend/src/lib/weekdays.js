// Bit 0 = segunda ... bit 6 = domingo (igual ao backend).
export const WEEKDAYS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'];

export function describeRecurrence(task) {
  if (task.recurrence_type === 'daily') return 'Todo dia';
  if (task.recurrence_type === 'once') {
    const [y, m, d] = (task.due_date ?? '').split('-');
    return `Uma vez em ${d}/${m}/${y}`;
  }
  return WEEKDAYS.filter((_, i) => task.weekdays & (1 << i)).join(', ');
}
