import { useCallback, useEffect, useState } from "react";
import api, { errorMessage } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import TaskForm from "../components/TaskForm.jsx";
import TaskList from "../components/TaskList.jsx";
import { useToast } from "../components/Toast.jsx";

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const toast = useToast();
  const [tasks, setTasks] = useState([]);
  const [editing, setEditing] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadTasks = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/tasks");
      setTasks(data);
    } catch (err) {
      toast.error(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  async function createTask(payload) {
    try {
      await api.post("/tasks", payload);
      toast.success("Task created");
      loadTasks();
    } catch (err) {
      toast.error(errorMessage(err));
    }
  }

  async function updateTask(payload) {
    try {
      await api.put(`/tasks/${editing.id}`, payload);
      toast.success("Task updated");
      setEditing(null);
      loadTasks();
    } catch (err) {
      toast.error(errorMessage(err));
    }
  }

  async function deleteTask(task) {
    try {
      await api.delete(`/tasks/${task.id}`);
      toast.success("Task deleted");
      loadTasks();
    } catch (err) {
      toast.error(errorMessage(err));
    }
  }

  return (
    <div className="dashboard">
      <header className="topbar">
        <div>
          <h1>Tasks</h1>
          <span className="muted">
            {user?.email} · <span className="role">{user?.role}</span>
          </span>
        </div>
        <button className="ghost" onClick={logout}>
          Log out
        </button>
      </header>

      {user?.role === "admin" && (
        <p className="admin-note">
          You are an admin — this list shows tasks from all users.
        </p>
      )}

      <TaskForm
        initial={editing}
        onSubmit={editing ? updateTask : createTask}
        onCancel={() => setEditing(null)}
      />

      {loading ? (
        <p className="muted">Loading tasks…</p>
      ) : (
        <TaskList tasks={tasks} onEdit={setEditing} onDelete={deleteTask} />
      )}
    </div>
  );
}
