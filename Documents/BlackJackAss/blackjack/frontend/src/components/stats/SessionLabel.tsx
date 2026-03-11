import { useState } from "react";
import { FiEdit2, FiCheck, FiX } from "react-icons/fi";

type Props = {
  sessionId: string;
  label: string | undefined;
  onSave: (label: string) => void;
};

export function SessionLabel({ sessionId, label, onSave }: Props) {
  const [isEditing, setIsEditing] = useState(false);
  const [editValue, setEditValue] = useState(label || "");

  const handleSave = () => {
    onSave(editValue.trim());
    setIsEditing(false);
  };

  const handleCancel = () => {
    setEditValue(label || "");
    setIsEditing(false);
  };

  if (isEditing) {
    return (
      <div className="flex gap-2 items-center">
        <input
          type="text"
          value={editValue}
          onChange={(e) => setEditValue(e.target.value)}
          placeholder="Session label..."
          className="flex-1 px-2 py-1 bg-zinc-700 text-white text-sm rounded border border-zinc-600 focus:border-blue-500 focus:outline-none"
          autoFocus
          maxLength={50}
        />
        <button
          onClick={handleSave}
          className="p-1 text-green-500 hover:text-green-400 transition"
          title="Save label"
        >
          <FiCheck size={16} />
        </button>
        <button
          onClick={handleCancel}
          className="p-1 text-red-500 hover:text-red-400 transition"
          title="Cancel"
        >
          <FiX size={16} />
        </button>
      </div>
    );
  }

  return (
    <div className="flex gap-2 items-center justify-between">
      <div className="flex-1">
        {label ? (
          <div className="text-sm font-medium text-zinc-100">{label}</div>
        ) : (
          <div className="text-xs text-zinc-500">No label</div>
        )}
        <div className="text-xs text-zinc-500 font-mono">{sessionId.slice(0, 8)}...</div>
      </div>
      <button
        onClick={() => setIsEditing(true)}
        className="p-1 text-zinc-400 hover:text-zinc-300 transition"
        title="Edit label"
      >
        <FiEdit2 size={16} />
      </button>
    </div>
  );
}
