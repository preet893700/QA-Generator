'use client';

import React, { useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, PerspectiveCamera, Stars } from '@react-three/drei';
import * as THREE from 'three';

function Mountain({ position, scale, color }: { position: [number, number, number], scale: [number, number, number], color: string }) {
  return (
    <mesh position={position} scale={scale}>
      <coneGeometry args={[1, 1, 4]} />
      <meshStandardMaterial color={color} flatShading />
    </mesh>
  );
}

function Tree({ position }: { position: [number, number, number] }) {
  return (
    <group position={position}>
      <mesh position={[0, 0.2, 0]}>
        <cylinderGeometry args={[0.05, 0.05, 0.4]} />
        <meshStandardMaterial color="#4a2c2a" />
      </mesh>
      <mesh position={[0, 0.5, 0]}>
        <coneGeometry args={[0.2, 0.4, 6]} />
        <meshStandardMaterial color="#1b4332" flatShading />
      </mesh>
    </group>
  );
}

function Scene() {
  const groupRef = useRef<THREE.Group>(null);

  useFrame((state) => {
    if (groupRef.current) {
      groupRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.1) * 0.1;
    }
  });

  return (
    <group ref={groupRef}>
      <Stars radius={100} depth={50} count={5000} factor={4} saturation={0} fade speed={1} />
      <ambientLight intensity={0.5} />
      <pointLight position={[10, 10, 10]} intensity={1} />
      
      {/* Mountains */}
      <Mountain position={[-4, 0, -5]} scale={[5, 8, 5]} color="#2d4a3e" />
      <Mountain position={[0, 0, -8]} scale={[8, 12, 8]} color="#1b4332" />
      <Mountain position={[5, 0, -6]} scale={[6, 9, 6]} color="#274e3d" />

      {/* Trees */}
      <Tree position={[-2, 0, -2]} />
      <Tree position={[-1.5, 0, -3]} />
      <Tree position={[1, 0, -2.5]} />
      <Tree position={[2.5, 0, -2]} />
      <Tree position={[0.5, 0, -1.5]} />

      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.1, 0]}>
        <planeGeometry args={[100, 100]} />
        <meshStandardMaterial color="#f8f9fa" />
      </mesh>
    </group>
  );
}

export default function Hero3D() {
  return (
    <div className="absolute inset-0 z-0 opacity-40">
      <Canvas shadows>
        <PerspectiveCamera makeDefault position={[0, 2, 10]} fov={50} />
        <Scene />
        <OrbitControls enableZoom={false} enablePan={false} maxPolarAngle={Math.PI / 2} minPolarAngle={Math.PI / 3} />
      </Canvas>
    </div>
  );
}
