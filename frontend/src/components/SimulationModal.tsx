import React, { useState, useEffect } from 'react';
import { X, Sliders, DollarSign, TrendingUp, AlertTriangle, ShieldCheck, RefreshCw } from 'lucide-react';
import { WhatIfSimulationResult } from '../types/analytics';
import { fetchSimulation } from '../services/api';

interface SimulationModalProps {
  datasetId: string;
  isOpen: boolean;
  onClose: () => void;
  initialSimulation?: WhatIfSimulationResult | null;
}

export const SimulationModal: React.FC<SimulationModalProps> = ({
  datasetId,
  isOpen,
  onClose,
  initialSimulation,
}) => {
  const [priceChange, setPriceChange] = useState<number>(0);
  const [marketingChange, setMarketingChange] = useState<number>(0);
  const [discountChange, setDiscountChange] = useState<number>(0);
  const [simulation, setSimulation] = useState<WhatIfSimulationResult | null>(initialSimulation || null);
  const [loading, setLoading] = useState<boolean>(false);

  useEffect(() => {
    if (isOpen) {
      runSimulation(priceChange, marketingChange, discountChange);
    }
  }, [isOpen, datasetId, priceChange, marketingChange, discountChange]);

  const runSimulation = async (p: number, m: number, d: number) => {
    setLoading(true);
    try {
      const res = await fetchSimulation({
        dataset_id: datasetId,
        price_change_pct: p,
        marketing_change_pct: m,
        discount_change_pct: d,
      });
      setSimulation(res);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setPriceChange(0);
    setMarketingChange(0);
    setDiscountChange(0);
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-slate-900 border border-slate-700 rounded-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto shadow-2xl flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-indigo-500/10 text-indigo-400 rounded-lg">
              <Sliders className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-white">"What-If" Scenario Financial Simulator</h2>
              <p className="text-xs text-slate-400">Microeconomic demand elasticity &amp; profit sensitivity modeling</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          {/* Sliders Container */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 bg-slate-800/40 border border-slate-700/60 p-5 rounded-xl">
            {/* Price slider */}
            <div className="space-y-2">
              <div className="flex justify-between text-xs">
                <span className="font-medium text-slate-300">Unit Price</span>
                <span className={`font-bold ${priceChange >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {priceChange > 0 ? `+${priceChange}%` : `${priceChange}%`}
                </span>
              </div>
              <input
                type="range"
                min={-20}
                max={20}
                step={1}
                value={priceChange}
                onChange={(e) => setPriceChange(Number(e.target.value))}
                className="w-full accent-indigo-500 cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-slate-500">
                <span>-20%</span>
                <span>0%</span>
                <span>+20%</span>
              </div>
            </div>

            {/* Marketing slider */}
            <div className="space-y-2">
              <div className="flex justify-between text-xs">
                <span className="font-medium text-slate-300">Ad / Marketing Spend</span>
                <span className={`font-bold ${marketingChange >= 0 ? 'text-indigo-400' : 'text-slate-400'}`}>
                  {marketingChange > 0 ? `+${marketingChange}%` : `${marketingChange}%`}
                </span>
              </div>
              <input
                type="range"
                min={-50}
                max={100}
                step={5}
                value={marketingChange}
                onChange={(e) => setMarketingChange(Number(e.target.value))}
                className="w-full accent-indigo-500 cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-slate-500">
                <span>-50%</span>
                <span>0%</span>
                <span>+100%</span>
              </div>
            </div>

            {/* Discount slider */}
            <div className="space-y-2">
              <div className="flex justify-between text-xs">
                <span className="font-medium text-slate-300">Discount Tier</span>
                <span className={`font-bold ${discountChange <= 0 ? 'text-emerald-400' : 'text-amber-400'}`}>
                  {discountChange > 0 ? `+${discountChange}%` : `${discountChange}%`}
                </span>
              </div>
              <input
                type="range"
                min={-30}
                max={30}
                step={2}
                value={discountChange}
                onChange={(e) => setDiscountChange(Number(e.target.value))}
                className="w-full accent-indigo-500 cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-slate-500">
                <span>-30%</span>
                <span>0%</span>
                <span>+30%</span>
              </div>
            </div>
          </div>

          {/* Reset button */}
          <div className="flex justify-end">
            <button
              onClick={handleReset}
              className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-indigo-400 transition"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Reset Sliders to Baseline
            </button>
          </div>

          {/* Simulation Results Card */}
          {simulation && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 rounded-xl bg-slate-800/60 border border-slate-700/60">
                  <div className="text-xs text-slate-400">Baseline Annual Profit</div>
                  <div className="text-xl font-bold text-slate-200 mt-1">
                    ${simulation.baseline_outcome.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-slate-800/60 border border-slate-700/60">
                  <div className="text-xs text-slate-400">Simulated Net Profit</div>
                  <div className="text-xl font-bold text-white mt-1">
                    ${simulation.simulated_outcome.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </div>
                </div>

                <div className={`p-4 rounded-xl border ${
                  simulation.delta_value >= 0
                    ? 'bg-emerald-500/10 border-emerald-500/30'
                    : 'bg-rose-500/10 border-rose-500/30'
                }`}>
                  <div className="text-xs text-slate-400">Expected Profit Impact</div>
                  <div className={`text-xl font-bold mt-1 flex items-center gap-2 ${
                    simulation.delta_value >= 0 ? 'text-emerald-400' : 'text-rose-400'
                  }`}>
                    <TrendingUp className="w-5 h-5" />
                    <span>{simulation.delta_value >= 0 ? `+$${simulation.delta_value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : `-$${Math.abs(simulation.delta_value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}</span>
                    <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-slate-900/60">
                      {simulation.delta_pct > 0 ? `+${simulation.delta_pct}%` : `${simulation.delta_pct}%`}
                    </span>
                  </div>
                </div>
              </div>

              {/* Strategic Risk Assessment */}
              <div className="p-4 rounded-xl bg-slate-800/40 border border-slate-700/60 flex items-start gap-3">
                <div className="mt-0.5">
                  {simulation.risk_level === 'Low' ? (
                    <ShieldCheck className="w-5 h-5 text-emerald-400" />
                  ) : simulation.risk_level === 'Moderate' ? (
                    <AlertTriangle className="w-5 h-5 text-amber-400" />
                  ) : (
                    <AlertTriangle className="w-5 h-5 text-rose-400" />
                  )}
                </div>
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-white">Strategic Assessment:</span>
                    <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${
                      simulation.risk_level === 'Low'
                        ? 'bg-emerald-500/20 text-emerald-300'
                        : simulation.risk_level === 'Moderate'
                        ? 'bg-amber-500/20 text-amber-300'
                        : 'bg-rose-500/20 text-rose-300'
                    }`}>
                      {simulation.risk_level} Risk Profile
                    </span>
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed">
                    {simulation.executive_recommendation}
                  </p>
                </div>
              </div>

              {/* Elasticity Methodology Footer */}
              <div className="text-[11px] text-slate-500 leading-normal border-t border-slate-800/80 pt-3">
                {simulation.formula_explanation}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-slate-800 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-1.5 text-xs font-medium rounded-lg bg-indigo-600 text-white hover:bg-indigo-500 transition"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
};

