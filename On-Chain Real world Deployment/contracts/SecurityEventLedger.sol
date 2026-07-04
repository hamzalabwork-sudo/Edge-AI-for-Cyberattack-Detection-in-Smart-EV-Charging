// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/// @title SecurityEventLedger
/// @notice On-chain record of edge-detected EV-charging security events,
/// gated by PoA^2 association-weighted validator consensus (Sec. III-B,
/// Eq. 3-4). Each entry anchors an edge node's intrusion-detection decision
/// E = {y, ts, n_i, h(X)} (Sec. III-A) alongside the consensus vote that
/// approved committing it to the ledger.
contract SecurityEventLedger {
    struct SecurityEvent {
        uint256 eventId;
        uint8 attackClass;           // 0=Normal .. 5=Unauthorized Access
        uint256 edgeNodeId;          // n_i
        bytes32 featureHash;         // h(X)
        bool committed;              // PoA^2 consensus outcome (Eq. 3)
        uint256 weightedYesScaled;   // association-weighted "yes" votes * 1e4
        uint256 totalWeightScaled;   // total association weight * 1e4
        uint256 timestamp;
    }

    mapping(uint256 => SecurityEvent) public events;
    uint256[] public eventIndex;

    event SecurityEventCommitted(uint256 indexed eventId, uint8 attackClass, uint256 edgeNodeId, bytes32 featureHash);
    event SecurityEventRejected(uint256 indexed eventId, uint256 weightedYesScaled, uint256 totalWeightScaled);

    /// @notice Records one edge node's detection decision plus the PoA^2
    /// consensus vote that approved (or rejected) committing it (Eq. 3-4).
    function recordSecurityEvent(
        uint256 eventId,
        uint8 attackClass,
        uint256 edgeNodeId,
        bytes32 featureHash,
        bool committed,
        uint256 weightedYesScaled,
        uint256 totalWeightScaled
    ) public {
        events[eventId] = SecurityEvent(
            eventId, attackClass, edgeNodeId, featureHash,
            committed, weightedYesScaled, totalWeightScaled, block.timestamp
        );
        eventIndex.push(eventId);

        if (committed) {
            emit SecurityEventCommitted(eventId, attackClass, edgeNodeId, featureHash);
        } else {
            emit SecurityEventRejected(eventId, weightedYesScaled, totalWeightScaled);
        }
    }

    function getEvent(uint256 eventId) public view returns (SecurityEvent memory) {
        return events[eventId];
    }

    function totalEvents() public view returns (uint256) {
        return eventIndex.length;
    }
}
