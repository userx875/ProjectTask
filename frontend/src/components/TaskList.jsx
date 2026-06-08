const STATUS_LABELS = {
  todo: "To do",
  in_progress: "In progress",
  done: "Done",
};

export default function TaskList({ tasks, onEdit, onDelete }) {
  if (!tasks.length) {
    return <p className="muted">No tasks yet. Create your first one above.</p>;
  }

  return (
    <ul className="task-list">
      {tasks.map((task) => (
        <li key={task.id} className="task-item">
          <div className="task-main">
            <span className={`badge badge-${task.status}`}>
              {STATUS_LABELS[task.status] || task.status}
            </span>
            <div>
              <strong>{task.title}</strong>
              {task.description && <p className="muted">{task.description}</p>}
            </div>
          </div>
          <div className="task-actions">
            <button className="ghost" onClick={() => onEdit(task)}>
              Edit
            </button>
            <button className="danger" onClick={() => onDelete(task)}>
              Delete
            </button>
          </div>
        </li>
      ))}
    </ul>
  );
}
