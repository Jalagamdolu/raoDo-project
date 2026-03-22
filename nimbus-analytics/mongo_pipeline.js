// NimbusAI MongoDB Aggregation Pipelines

// Note regarding Data Anomalies:
// The production database contains mixed ID formats (customerId, customer_id, userId) 
// and mixed timestamps (ISODate and strings). In a true MongoDB environment, 
// dynamic field references and $dateFromString conditional parsing are used.

// 1. Calculate Feature Usage Frequency
db.user_activity_logs.aggregate([
  {
    $group: {
      _id: "$feature_used",
      usage_count: { $sum: 1 }
    }
  },
  {
    $sort: { usage_count: -1 }
  }
]);

// 2. Calculate Average Session Duration
db.user_activity_logs.aggregate([
  {
    $match: {
      duration_seconds: { $type: "number" } // Exclude null/missing durations
    }
  },
  {
    $group: {
      _id: null,
      avg_session_duration_seconds: { $avg: "$duration_seconds" }
    }
  }
]);

// 3. Normalizing Customer IDs and calculating Sessions Per User
db.user_activity_logs.aggregate([
  {
    $addFields: {
      normalized_id: {
        $cond: [
          { $ifNull: ["$customer_id", false] }, "$customer_id",
          { $cond: [
              { $ifNull: ["$customerId", false] }, "$customerId",
              "$userId"
            ]
          }
        ]
      }
    }
  },
  {
    $group: {
      _id: {
        customer: "$normalized_id"
      },
      total_sessions: { $sum: 1 }
    }
  },
  {
    $group: {
      _id: null,
      avg_sessions_per_user: { $avg: "$total_sessions" }
    }
  }
]);
