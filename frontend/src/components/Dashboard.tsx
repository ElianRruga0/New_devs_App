import React, { useEffect, useState } from "react";
import { RevenueSummary } from "./RevenueSummary";
import { SecureAPI } from "../lib/secureApi";

interface Property {
  id: string;
  name: string;
}

const Dashboard: React.FC = () => {
  const [properties, setProperties] = useState<Property[]>([]);
  const [selectedProperty, setSelectedProperty] = useState('');
  const [period, setPeriod] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    SecureAPI.getDashboardProperties()
      .then((result) => {
        setProperties(result);
        setSelectedProperty(result[0]?.id ?? '');
      })
      .catch((err) => {
        setError('Failed to load properties');
        console.error(err);
      });
  }, []);

  return (
    <div className="p-4 lg:p-6 min-h-full">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-2xl font-bold mb-6 text-gray-900">Property Management Dashboard</h1>

        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4 lg:p-6">
          <div className="mb-6">
            <div className="flex flex-col sm:flex-row sm:justify-between sm:items-start gap-4">
              <div>
                <h2 className="text-lg lg:text-xl font-medium text-gray-900 mb-2">Revenue Overview</h2>
                <p className="text-sm lg:text-base text-gray-600">
                  Monthly performance insights for your properties
                </p>
              </div>
              
              <div className="flex flex-col sm:flex-row gap-4">
                {/* Month Selector */}
                <div className="flex flex-col sm:items-end">
                  <label htmlFor="revenue-month" className="text-xs font-medium text-gray-700 mb-1">Month (empty for all time)</label>
                  <input
                    id="revenue-month"
                    type="month"
                    placeholder="YYYY-MM"
                    onChange={(e) => {
                      // The value is incomplete while the year is still being typed
                      if (e.target.value === '' || /^20\d{2}-(0[1-9]|1[0-2])$/.test(e.target.value)) {
                        setPeriod(e.target.value);
                      }
                    }}
                    className="block w-full sm:w-auto px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 text-sm"
                  />
                </div>

                {/* Property Selector */}
                <div className="flex flex-col sm:items-end">
                  <label htmlFor="revenue-property" className="text-xs font-medium text-gray-700 mb-1">Select Property</label>
                  <select
                    id="revenue-property"
                    value={selectedProperty}
                    onChange={(e) => setSelectedProperty(e.target.value)}
                    className="block w-full sm:w-auto min-w-[200px] px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 text-sm"
                  >
                    {properties.map((property) => (
                      <option key={property.id} value={property.id}>
                        {property.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
          </div>

          <div className="space-y-6">
            {error && <div className="p-4 text-red-500 bg-red-50 rounded-lg">{error}</div>}
            {selectedProperty && <RevenueSummary propertyId={selectedProperty} period={period} />}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
