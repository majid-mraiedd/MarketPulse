import os
from src.core.simulator import Simulator

def main():
    print("Initializing MarketPulse Sandbox Environment...\n")
    
    sim = Simulator()
    
    # Check if we have any accounts loaded
    sim.load_all_accounts()
    
    if not sim.accounts:
        print("No accounts found. Creating test accounts...")
        # Create a conservative investor
        sim.create_account("Alice_Conservative", initial_balance=50000.0, risk_profile="conservative")
        # Create an aggressive investor
        sim.create_account("Bob_Aggressive", initial_balance=10000.0, risk_profile="aggressive")
        
    print(f"\nLoaded {len(sim.accounts)} active accounts.\n")
    
    print("--- STARTING CYCLE ---")
    sim.run_cycle()
    print("--- CYCLE COMPLETE ---\n")
    
    # Print out balances
    for acc in sim.accounts:
        print(f"[{acc.account_id}] Balance: ${acc.balance:.2f} | Positions: {acc.positions}")

if __name__ == "__main__":
    main()
