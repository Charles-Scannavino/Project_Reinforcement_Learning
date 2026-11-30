"""Official course evaluation function preserved verbatim from the project notebook.

DO NOT MODIFY ``evaluate_agent`` below: the grading protocol requires running
the exact instructor-supplied evaluator without altering its control flow,
metric parsing, or CSV serialization.
"""

import time

import pandas as pd


def evaluate_agent(
    agent,
    env,
    num_episodes=10,
    max_steps=None,
    render=False,
    csv_path="evaluation_results.csv",
    renderer_logs_dir="render_logs",
):
    """
    Evaluate the agent on the environment for a number of episodes.
    """

    results = []
    for ep in range(num_episodes):
        obs, _info = env.reset()
        done = False
        truncated = False
        step = 0
        reward_total = 0.0
        while not done and not truncated:
            action = agent.choose_action_eval(obs)
            obs, reward, done, truncated, _info = env.step(action)
            reward_total += reward
            step += 1
            if (max_steps is not None) and (step >= max_steps):
                break

        # Get metrics from the environment
        metrics = env.get_metrics()
        # Transform metrics
        # Assume metrics contain keys "Portfolio Return" and "Market Return" as strings like "45.24%"
        port_ret = float(metrics["Portfolio Return"].strip("%")) / 100.0
        market_ret = float(metrics["Market Return"].strip("%")) / 100.0

        results.append(
            {
                "episode": ep + 1,
                "portfolio_return": port_ret,
                "market_return": market_ret,
                "excess_return": port_ret - market_ret,
                "steps": step,
                "total_reward": reward_total,
            }
        )
        if render:
            print(
                f"Eval Episode {ep + 1}: Total Reward: {reward_total:.2f}, Portfolio Return: {port_ret:.2%}, Market Return: {market_ret:.2%}, Excess Return: {(port_ret - market_ret):.2%}, Steps: {step}"
            )
            time.sleep(
                1
            )  # Pause between episodes in case the execution is too fast and files are not saved properly
            env.save_for_render(dir=renderer_logs_dir)

    df_results = pd.DataFrame(results)

    df_results.to_csv(csv_path, index=False)
    print(f"Saved submission to {csv_path}")

    return df_results
