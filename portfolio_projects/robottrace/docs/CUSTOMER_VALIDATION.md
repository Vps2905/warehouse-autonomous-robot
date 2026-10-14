# Customer-validation plan

## Decision to validate

Before expanding RobotTrace, determine whether robotics teams value upstream data triage more than post-upload search or downstream model-error analysis.

## Interview target

Three perception or data leads at AMR, UAV, delivery-robot, or industrial-robot companies that review at least one mission log per week.

## Questions

1. Walk me through what happens after a robot mission produces camera and telemetry logs.
2. How do you decide which frames or clips should be labeled?
3. What percentage of uploaded data is repetitive or discarded later?
4. Which rare events are hardest to find today?
5. What metadata must remain synchronized with a selected image or clip?
6. Where would a ranked incident queue fit into your current workflow?
7. What would prevent you from trusting an automatic selector?
8. Which outcome matters most: annotation cost, issue discovery speed, rare-event recall, or model improvement?

## Real-data experiment

- Input: 30–60 minutes of one ROS bag or UAV flight log with synchronized camera, detections, and telemetry.
- Review budget: equal frame count for RobotTrace, uniform, and random selection.
- Reviewers: two people independently mark whether each frame contains a useful or safety-relevant event.
- Primary metric: useful events found per 100 reviewed frames.
- Guardrails: rare-event recall, inter-reviewer agreement, duplicated episodes, and compute time.
- Promotion rule: proceed to product integration only if RobotTrace beats both baselines without materially reducing rare-event recall.

## Questions left open

- Should selection happen on the robot, after upload, or inside Labellerr?
- Should the unit of review be a frame, a short clip, or a synchronized sensor episode?
- Which score explanations are useful to reviewers versus engineering leads?
- Can corrected labels be pulled back to calibrate risk scoring per customer?
