import React, { useEffect, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Circle, Popup, useMap } from 'react-leaflet';
import { PRIORITY_COLORS, PriorityBadge } from '../common/UI';

function RecenterMap({ center }) {
  const map = useMap();
  useEffect(() => {
    if (center && center.length === 2) {
      map.setView(center, map.getZoom(), { animate: true });
    }
  }, [center, map]);
  return null;
}

export default function IncidentMap({
  center = [12.9716, 77.5946],
  markers = [],
  showHotspots = true,
  onSelectCluster,
  height = '500px',
}) {
  const [tileError, setTileError] = useState(false);

  return (
    <div className="relative overflow-hidden rounded-xl border border-[#DCE5E0] bg-surface-subtle">
      {tileError && (
        <div className="bg-amberwarm-soft border-b border-[#EDD39B] px-3 py-2 text-xs text-[#7A5110]">
          OpenStreetMap tiles could not load (check internet connection). Marker coordinates and area concentration stats remain accurate below.
        </div>
      )}
      <div style={{ height }} className="w-full">
        <MapContainer
          center={center}
          zoom={12}
          scrollWheelZoom
          style={{ height: '100%', width: '100%' }}
        >
          <RecenterMap center={center} />
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            eventHandlers={{
              tileerror: () => setTileError(true),
            }}
          />

          {/* Soft hotspot concentration rings for multi-report incidents */}
          {showHotspots &&
            markers
              .filter((m) => m.complaint_count >= 5)
              .map((m) => (
                <Circle
                  key={`heat-${m.cluster_id}`}
                  center={[m.center_lat, m.center_lng]}
                  radius={Math.min(1100, 180 + m.complaint_count * 42)}
                  pathOptions={{
                    color: PRIORITY_COLORS[m.priority_level] || '#123B35',
                    weight: 0,
                    fillColor: PRIORITY_COLORS[m.priority_level] || '#123B35',
                    fillOpacity: m.priority_level === 'Critical' ? 0.16 : 0.1,
                  }}
                />
              ))}

          {/* Cluster markers */}
          {markers.map((m) => {
            const color = PRIORITY_COLORS[m.priority_level] || '#123B35';
            const radius = Math.min(20, Math.max(7, 5 + Math.sqrt(m.complaint_count) * 3.1));
            return (
              <CircleMarker
                key={m.cluster_id}
                center={[m.center_lat, m.center_lng]}
                radius={radius}
                pathOptions={{
                  color: '#FFFFFF',
                  weight: 2,
                  fillColor: color,
                  fillOpacity: 0.9,
                }}
              >
                <Popup maxWidth={270}>
                  <div className="space-y-1.5 py-0.5 text-slateink">
                    <div className="flex items-center justify-between gap-2">
                      <span className="rounded bg-forest px-1.5 py-0.5 text-[10px] font-bold text-white">
                        {m.code}
                      </span>
                      <PriorityBadge level={m.priority_level} score={m.priority_score} />
                    </div>
                    <p className="text-xs font-bold leading-snug text-forest">{m.title}</p>
                    <p className="text-[11px] text-slateink-muted">{m.primary_location}</p>
                    <div className="flex items-center justify-between border-t border-slate-100 pt-1.5 text-[11px]">
                      <span><strong>{m.complaint_count}</strong> complaints</span>
                      <span className="text-slateink-soft">{m.primary_category}</span>
                    </div>
                    {onSelectCluster && (
                      <button
                        type="button"
                        onClick={() => onSelectCluster(m.cluster_id)}
                        className="mt-1 w-full rounded-md bg-mint px-2 py-1 text-[11px] font-semibold text-forest hover:bg-mint-strong"
                      >
                        Inspect Supporting Complaints →
                      </button>
                    )}
                  </div>
                </Popup>
              </CircleMarker>
            );
          })}
        </MapContainer>
      </div>
    </div>
  );
}
