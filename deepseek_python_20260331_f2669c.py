"""
Data processor for land cover change matrix
Processes the Excel matrix and generates insights for the dashboard
"""

import pandas as pd
import numpy as np

class LandCoverProcessor:
    def __init__(self, excel_path):
        """
        Initialize the processor with the Excel file path
        
        Args:
            excel_path (str): Path to the Excel file containing the matrix
        """
        self.excel_path = excel_path
        self.raw_data = None
        self.categories = None
        self.gains = None
        self.losses = None
        self.net_changes = None
        self.transitions = None
        
    def load_data(self):
        """
        Load and process the Excel matrix data
        """
        # Read the Excel file
        self.raw_data = pd.read_excel(self.excel_path, index_col=0)
        
        # Get categories (row and column names should match)
        self.categories = self.raw_data.index.tolist()
        
        # Clean the data (ensure numeric values)
        self.raw_data = self.raw_data.apply(pd.to_numeric, errors='coerce').fillna(0)
        
        # Calculate gains (positive values from the perspective of column categories)
        # Gains represent areas that became category X (from other categories)
        self.gains = {}
        for col in self.categories:
            # Sum of positive transitions INTO this category
            gains_col = self.raw_data[col][self.raw_data[col] > 0].sum()
            self.gains[col] = gains_col
        
        # Calculate losses (negative values from the perspective of row categories)
        # Losses represent areas that changed FROM category Y to others
        self.losses = {}
        for idx in self.categories:
            # Sum of negative values (losses) FROM this category
            losses_row = -self.raw_data.loc[idx][self.raw_data.loc[idx] < 0].sum()
            self.losses[idx] = losses_row
        
        # Calculate net change
        self.net_changes = {}
        for cat in self.categories:
            self.net_changes[cat] = self.gains.get(cat, 0) - self.losses.get(cat, 0)
        
        # Process transitions (significant changes between categories)
        self.transitions = []
        for row in self.categories:
            for col in self.categories:
                if row != col:  # Exclude diagonal (no change)
                    value = self.raw_data.loc[row, col]
                    if abs(value) > 100:  # Only show significant changes (>100 ha)
                        self.transitions.append({
                            'from': row,
                            'to': col,
                            'value': value,
                            'type': 'Ganancia' if value > 0 else 'Pérdida'
                        })
        
        # Sort transitions by absolute value
        self.transitions.sort(key=lambda x: abs(x['value']), reverse=True)
        
        return self
    
    def get_summary_stats(self):
        """
        Get summary statistics for the dashboard
        """
        total_gains = sum(self.gains.values())
        total_losses = sum(self.losses.values())
        net_change = total_gains - total_losses
        
        return {
            'total_gains': total_gains,
            'total_losses': total_losses,
            'net_change': net_change,
            'categories_count': len(self.categories),
            'top_gainers': sorted(self.gains.items(), key=lambda x: x[1], reverse=True)[:5],
            'top_losers': sorted(self.losses.items(), key=lambda x: x[1], reverse=True)[:5]
        }
    
    def get_balance_dataframe(self):
        """
        Create a balance DataFrame showing gains, losses, and net changes
        """
        balance_data = []
        for cat in self.categories:
            balance_data.append({
                'Categoría': cat,
                'Ganancias (ha)': round(self.gains.get(cat, 0), 2),
                'Pérdidas (ha)': round(self.losses.get(cat, 0), 2),
                'Cambio Neto (ha)': round(self.net_changes.get(cat, 0), 2)
            })
        
        df = pd.DataFrame(balance_data)
        df = df.sort_values('Cambio Neto (ha)', ascending=False)
        return df
    
    def get_transitions_dataframe(self):
        """
        Create a DataFrame of significant transitions
        """
        df = pd.DataFrame(self.transitions)
        if not df.empty:
            df['value'] = df['value'].round(2)
        return df

    def get_sankey_data(self, threshold=100):
        """
        Prepare data for Sankey diagram showing flows between categories
        
        Args:
            threshold (int): Minimum flow value to include (in hectares)
        
        Returns:
            dict: Nodes and links for Sankey diagram
        """
        # Filter transitions above threshold
        significant_transitions = [t for t in self.transitions if abs(t['value']) >= threshold]
        
        # Create nodes (unique categories)
        nodes = list(set([t['from'] for t in significant_transitions] + 
                         [t['to'] for t in significant_transitions]))
        
        # Create node index mapping
        node_indices = {node: idx for idx, node in enumerate(nodes)}
        
        # Create links
        links = []
        for t in significant_transitions:
            if t['value'] > 0:  # Only positive flows for Sankey
                links.append({
                    'source': node_indices[t['from']],
                    'target': node_indices[t['to']],
                    'value': abs(t['value'])
                })
        
        return {
            'nodes': nodes,
            'links': links
        }