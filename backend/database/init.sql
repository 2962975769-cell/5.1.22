-- 智能汽车共享与健康管理平台数据库初始化脚本
-- 创建数据库
CREATE DATABASE IF NOT EXISTS smart_car_platform 
DEFAULT CHARACTER SET utf8mb4 
DEFAULT COLLATE utf8mb4_unicode_ci;

-- 使用数据库
USE smart_car_platform;

-- 创建用户（如果需要的话）
-- CREATE USER IF NOT EXISTS 'smart_car'@'localhost' IDENTIFIED BY 'password';
-- GRANT ALL PRIVILEGES ON smart_car_platform.* TO 'smart_car'@'localhost';
-- FLUSH PRIVILEGES;

-- 插入初始服务类型数据
INSERT INTO service_types (name, code, description, base_price, price_per_km, price_per_minute, is_active, min_credit_score, created_at, updated_at)
VALUES 
('网约车', 'ride_hailing', '普通网约车服务', 15.00, 2.50, 0.50, TRUE, 70.0, NOW(), NOW()),
('拼车', 'carpool', '多人拼车服务', 8.00, 1.20, 0.30, TRUE, 70.0, NOW(), NOW()),
('代驾', 'chauffer', '代驾司机服务', 30.00, 3.00, 0.80, TRUE, 80.0, NOW(), NOW()),
('代泊车', 'valet', '代客泊车服务', 20.00, 0.00, 0.50, TRUE, 70.0, NOW(), NOW()),
('租车', 'car_rental', '车辆租赁服务', 100.00, 0.00, 0.00, TRUE, 75.0, NOW(), NOW()),
('试驾', 'test_drive', '车辆试驾服务', 0.00, 0.00, 0.00, TRUE, 70.0, NOW(), NOW());

-- 插入社区分类数据
INSERT INTO community_categories (name, code, description, icon, color, sort_order, is_active, created_at, updated_at)
VALUES 
('试驾聚会', 'test_drive', '新车试驾、车友试驾活动', 'Car', '#409EFF', 1, TRUE, NOW(), NOW()),
('维修培训', 'maintenance', '汽车维修、保养技能培训', 'Tools', '#67C23A', 2, TRUE, NOW(), NOW()),
('车友聚会', 'meetup', '线下车友聚会、交流活动', 'User', '#E6A23C', 3, TRUE, NOW(), NOW()),
('赛车活动', 'race', '赛车体验、竞速活动', 'Trophy', '#F56C6C', 4, TRUE, NOW(), NOW()),
('技术讲座', 'seminar', '汽车技术、安全驾驶讲座', 'Microphone', '#909399', 5, TRUE, NOW(), NOW()),
('公益活动', 'charity', '公益慈善、爱心活动', 'Heart', '#E91E63', 6, TRUE, NOW(), NOW());
