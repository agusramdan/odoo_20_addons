# 08. Decide Coretax export behavior after a PPh correction

Status: resolved
Type: grilling
Blocked by: 02, 03

## Question

How should the Odoo export represent a correction, cancellation, or replacement of a finalized PPh snapshot when the original XML may be ungenerated, imported but not issued, or already issued in Coretax? Decide whether Odoo generates a replacement import file only, records the Coretax document/action reference, or supports another explicitly verified path. Preserve the existing immutable snapshot and explicit correction workflow.

Do not imply that the Coretax XML payload itself can correct or cancel a document unless the current official format supports that action.

## Answer

Each generated XML batch is immutable and tied to its PPh snapshot. For a corrected or replacement snapshot, Odoo generates a new batch; the tax user performs the correction or cancellation in Coretax and records the relevant Coretax document/action reference in Odoo. The addon does not encode correction or cancellation actions in XML or submit them directly.
