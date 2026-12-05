import { useApi } from '../../hooks/useApi';
import { Feature } from '../../types';
import { Spinner } from '../Spinner/Spinner';
import { FeatureCard } from '../FeatureCard/FeatureCard';

export function FeatureGrid({ maxWidth = 280 }: { maxWidth?: number } = {}) {
  const { data: features, loading, error } = useApi<Feature[]>("features");

  if (loading) return <Spinner />;
  if (error) return (
    <div className="text-red-500">
      <strong>Error:</strong> {error.message}
      <br />
      <small>Check: API reachable at http://localhost:8000/api/features</small>
    </div>
  );
  if (!features) return <div className="text-gray-500">Loading features...</div>;

  // API returns {"features": [...]} - extract the features array
  const featureList = features ? (Array.isArray(features) ? features : features.features) : [];

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: '1rem', maxWidth: `${maxWidth}px` }}>
      {featureList.map((feature) => (
        <FeatureCard key={feature.id} feature={feature} />
      ))}
    </div>
  );
}
