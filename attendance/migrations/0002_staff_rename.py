from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("attendance", "0001_initial"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="attendancerecord",
            name="unique_student_attendance_per_day",
        ),
        migrations.RenameModel(
            old_name="Student",
            new_name="Staff",
        ),
        migrations.RenameField(
            model_name="staff",
            old_name="student_code",
            new_name="staff_code",
        ),
        migrations.RenameField(
            model_name="attendancerecord",
            old_name="student",
            new_name="staff",
        ),
        migrations.AlterModelOptions(
            name="staff",
            options={"ordering": ["staff_code"]},
        ),
        migrations.AddConstraint(
            model_name="attendancerecord",
            constraint=models.UniqueConstraint(
                fields=("staff", "attendance_date"),
                name="unique_staff_attendance_per_day",
            ),
        ),
    ]
