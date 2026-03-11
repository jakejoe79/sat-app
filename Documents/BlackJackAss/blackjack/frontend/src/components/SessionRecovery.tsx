import { useEffect, useState } from 'react';
import { useGameStore } from '../store/gameStore';

/**
 * SessionRecovery component
 * Prompts user to resume or start a new game when a saved session is found
 */
export function SessionRecovery() {
  const [showModal, setShowModal] = useState(false);
  const restoreSession = useGameStore((state) => state.restoreSession);
  const clearSession = useGameStore((state) => state.clearSession);

  useEffect(() => {
    const saved = localStorage.getItem('gameStore');
    if (saved) {
      setShowModal(true);
    }
  }, []);

  const handleResume = () => {
    const success = restoreSession();
    if (success) {
      setShowModal(false);
    }
  };

  const handleNewGame = () => {
    clearSession();
    setShowModal(false);
  };

  if (!showModal) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-8 max-w-md shadow-lg">
        <h2 className="text-2xl font-bold mb-4">Resume Previous Session?</h2>
        <p className="text-gray-600 mb-6">
          A saved game was found with your card counting progress and bankroll.
        </p>
        <div className="flex gap-4">
          <button
            onClick={handleResume}
            className="flex-1 bg-green-600 hover:bg-green-700 text-white font-bold py-2 px-4 rounded"
          >
            Resume Game
          </button>
          <button
            onClick={handleNewGame}
            className="flex-1 bg-gray-600 hover:bg-gray-700 text-white font-bold py-2 px-4 rounded"
          >
            Start New Game
          </button>
        </div>
      </div>
    </div>
  );
}
