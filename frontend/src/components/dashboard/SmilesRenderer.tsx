'use client';

import { useEffect, useRef, useState } from 'react';
import SmilesDrawer from 'smiles-drawer';

interface SmilesRendererProps {
  smiles: string;
  width?: number;
  height?: number;
}

export function SmilesRenderer({ smiles, width = 200, height = 200 }: SmilesRendererProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (canvasRef.current!) {
      try {
        const options = { width, height };
        const drawer = new SmilesDrawer.Drawer(options);

        SmilesDrawer.parse(smiles, (tree: unknown) => {
          drawer.draw(tree, canvasRef.current!, 'light', false);
          setError(false);
        }, () => {
          setError(true);
        });
      } catch {
        setError(true);
      }
    }
  }, [smiles, width, height]);

  if (error) {
    return (
      <div
        className="flex items-center justify-center bg-gray-100 dark:bg-gray-800 rounded-md"
        style={{ width, height }}
      >
        <span className="text-sm text-gray-500 break-all p-2">{smiles}</span>
      </div>
    );
  }

  return <canvas ref={canvasRef} width={width} height={height} />;
}
